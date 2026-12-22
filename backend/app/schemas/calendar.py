from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from .common import HourMinute, ItemKind, PersonKey, ReminderDays, text


class EventIn(BaseModel):
    """Pełne dane wydarzenia (tworzenie i edycja — formularz zawsze wysyła całość)."""

    title: text(200)
    person: PersonKey
    start_date: date
    end_date: date | None = None  # brak = jednodniowe
    start_time: HourMinute | None = None
    end_time: HourMinute | None = None
    note: text(1000, min_length=0) = ""
    reminder_days: ReminderDays | None = None

    @model_validator(mode="after")
    def _check_range(self) -> Self:
        if self.end_date is None:
            self.end_date = self.start_date
        if self.end_date < self.start_date:
            raise ValueError("Koniec nie może być przed początkiem")
        if self.end_time and not self.start_time:
            raise ValueError("Podaj godzinę rozpoczęcia")
        if self.start_time and self.end_time and self.end_date == self.start_date and self.end_time < self.start_time:
            raise ValueError("Koniec nie może być przed początkiem")
        return self


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    # "event" = wydarzenie z kalendarza, "chore" = termin czynności (id = id czynności).
    kind: ItemKind = "event"
    id: int
    title: str
    person: str | None
    start_date: date
    end_date: date
    start_time: HourMinute | None
    end_time: HourMinute | None
    note: str
    reminder_days: int | None = None
