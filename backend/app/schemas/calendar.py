from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from .common import HourMinute, ItemKind, PersonKey, RecurrenceKey, ReminderDays, text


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
    recurrence: RecurrenceKey | None = None  # brak = jednorazowe
    repeat_until: date | None = None  # tylko dla cyklicznych; brak = bez końca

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
        if self.recurrence is None:
            self.repeat_until = None
        elif self.repeat_until is not None and self.repeat_until < self.start_date:
            raise ValueError("Powtarzanie nie może kończyć się przed pierwszym wydarzeniem")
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
    recurrence: str | None = None
    recurrence_label: str | None = None
    repeat_until: date | None = None
    # Daty pierwszego wystąpienia (do edycji całej serii); start_date/end_date = to wystąpienie.
    series_start: date | None = None
    series_end: date | None = None


class EventListItem(EventOut):
    """Pozycja listy wydarzeń: wystąpienie trwające lub najbliższe (po końcu serii — ostatnie)."""

    past: bool
