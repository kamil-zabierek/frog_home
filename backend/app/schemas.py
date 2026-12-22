from datetime import date, datetime

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .constants import CATEGORY_KEYS, DEFAULT_CATEGORY, INTERVAL_KEYS, PERSON_KEYS, REMINDER_DAYS


def _check_category(v: str | None) -> str | None:
    if v is not None and v not in CATEGORY_KEYS:
        raise ValueError(f"Nieznana kategoria: {v}")
    return v


def _check_reminder(v: int | None) -> int | None:
    if v is not None and v not in REMINDER_DAYS:
        raise ValueError("Przypomnienie: 1, 3, 5, 7 lub 14 dni przed")
    return v


def _check_interval(v: str | None) -> str | None:
    if v is not None and v not in INTERVAL_KEYS:
        raise ValueError(f"Nieznany interwał: {v}")
    return v


class ShoppingItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = DEFAULT_CATEGORY

    _cat = field_validator("category")(_check_category)


class ShoppingItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = None
    bought: bool | None = None

    _cat = field_validator("category")(_check_category)


class ShoppingItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    bought: bool


class KnownProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str


class AdminProductOut(KnownProductOut):
    uses: int


class AdminProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = DEFAULT_CATEGORY

    _cat = field_validator("category")(_check_category)


class AdminProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = None

    _cat = field_validator("category")(_check_category)


class CategoryOrderIn(BaseModel):
    keys: list[str]

    @field_validator("keys")
    @classmethod
    def _check_keys(cls, v: list[str]) -> list[str]:
        if sorted(v) != sorted(CATEGORY_KEYS):
            raise ValueError("Lista musi zawierać każdą kategorię dokładnie raz")
        return v


class ChoreCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    interval: str
    # Konkretny termin zamiast wyliczonego z interwału (opcjonalnie).
    due_date: date | None = None
    person: str | None = None
    in_calendar: bool = False
    reminder_days: int | None = None

    _int = field_validator("interval")(_check_interval)
    _rem = field_validator("reminder_days")(_check_reminder)
    _person = field_validator("person")(lambda v: _check_person(v))


class ChoreUpdate(BaseModel):
    """Zmieniane są tylko przesłane pola; `due_date: null` / `person: null` kasują wartość."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    interval: str | None = None
    due_date: date | None = None
    person: str | None = None
    in_calendar: bool | None = None
    reminder_days: int | None = None

    _int = field_validator("interval")(_check_interval)
    _rem = field_validator("reminder_days")(_check_reminder)
    _person = field_validator("person")(lambda v: _check_person(v))


class ChoreOut(BaseModel):
    id: int
    name: str
    interval: str
    interval_label: str
    last_done: date | None
    due_date: date | None  # None = jednorazowa bez terminu
    due_manual: bool  # termin ustawiony ręcznie
    done: bool
    overdue: bool
    person: str | None
    in_calendar: bool
    reminder_days: int | None


class AlertOut(BaseModel):
    chore_id: int
    title: str
    subtitle: str


_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _check_person(v: str | None) -> str | None:
    if v is not None and v not in PERSON_KEYS:
        raise ValueError(f"Nieznana osoba: {v}")
    return v


def _check_time(v: str | None) -> str | None:
    if v is not None and not _TIME_RE.match(v):
        raise ValueError("Godzina w formacie GG:MM")
    return v


class EventIn(BaseModel):
    """Pełne dane wydarzenia (tworzenie i edycja — formularz zawsze wysyła całość)."""

    title: str = Field(min_length=1, max_length=200)
    person: str
    start_date: date
    end_date: date | None = None
    start_time: str | None = None
    end_time: str | None = None
    note: str = Field(default="", max_length=1000)
    reminder_days: int | None = None

    _person = field_validator("person")(_check_person)
    _rem = field_validator("reminder_days")(_check_reminder)
    _times = field_validator("start_time", "end_time")(_check_time)

    @model_validator(mode="after")
    def _check_range(self):
        if self.end_date is None:
            self.end_date = self.start_date
        if self.end_date < self.start_date:
            raise ValueError("Koniec nie może być przed początkiem")
        if self.end_time and not self.start_time:
            raise ValueError("Podaj godzinę rozpoczęcia")
        if (
            self.start_time
            and self.end_time
            and self.end_date == self.start_date
            and self.end_time < self.start_time
        ):
            raise ValueError("Koniec nie może być przed początkiem")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    # "event" = wydarzenie z kalendarza, "chore" = termin czynności (id = id czynności).
    kind: str = "event"
    id: int
    title: str
    person: str | None
    start_date: date
    end_date: date
    start_time: str | None
    end_time: str | None
    note: str
    reminder_days: int | None = None


class NotificationOut(BaseModel):
    id: int  # stały identyfikator powiadomienia na telefonie
    title: str
    body: str
    at: datetime  # kiedy pokazać (ze strefą czasową)


class ReminderOut(BaseModel):
    kind: str  # "event" | "chore"
    id: int
    title: str
    subtitle: str
    color: str
    date: date  # termin, którego dotyczy przypomnienie (do zamknięcia)
