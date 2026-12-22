from datetime import date

from pydantic import BaseModel

from .common import IntervalKey, PersonKey, ReminderDays, text

ChoreName = text(200)


class ChoreCreate(BaseModel):
    name: ChoreName
    interval: IntervalKey
    # Konkretny termin zamiast wyliczonego z interwału (opcjonalnie).
    due_date: date | None = None
    person: PersonKey | None = None
    in_calendar: bool = False
    reminder_days: ReminderDays | None = None


class ChoreUpdate(BaseModel):
    """Zmieniane są tylko przesłane pola; `due_date`, `person`, `reminder_days` = null kasują wartość."""

    name: ChoreName | None = None
    interval: IntervalKey | None = None
    due_date: date | None = None
    person: PersonKey | None = None
    in_calendar: bool | None = None
    reminder_days: ReminderDays | None = None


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
