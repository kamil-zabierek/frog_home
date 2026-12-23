"""Wydarzenia kalendarza: rozpisanie serii cyklicznych na wystąpienia, wspólne dla kalendarza,
listy wydarzeń, ekranu „Dziś”, przypomnień i powiadomień."""

from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models
from ..constants import RECURRENCES, Interval
from ..schedule import next_occurrence, occurrences
from ..schemas.calendar import EventOut


def interval(ev: models.CalendarEvent) -> Interval | None:
    return RECURRENCES.get(ev.recurrence) if ev.recurrence else None


def to_out(ev: models.CalendarEvent, start: date | None = None, end: date | None = None) -> EventOut:
    """Wydarzenie jako wystąpienie [start, end] (domyślnie pierwsze)."""
    rec = interval(ev)
    return EventOut(
        kind="event",
        id=ev.id,
        title=ev.title,
        person=ev.person,
        start_date=start or ev.start_date,
        end_date=end or ev.end_date,
        start_time=ev.start_time,
        end_time=ev.end_time,
        note=ev.note,
        reminder_days=ev.reminder_days,
        recurrence=ev.recurrence,
        recurrence_label=rec.label if rec else None,
        repeat_until=ev.repeat_until,
        series_start=ev.start_date,
        series_end=ev.end_date,
    )


def _sort_key(e: EventOut):
    # Całodniowe (bez godziny) najpierw, potem wg godziny.
    return (e.start_date, e.start_time is not None, e.start_time or 0, e.id)


def between(db: Session, start: date, end: date) -> list[EventOut]:
    """Wystąpienia wydarzeń zahaczające o [start, end], posortowane."""
    rows = db.scalars(
        select(models.CalendarEvent).where(
            models.CalendarEvent.start_date <= end,
            or_(models.CalendarEvent.recurrence.is_not(None), models.CalendarEvent.end_date >= start),
        )
    )
    result = [
        to_out(ev, s, e)
        for ev in rows
        for s, e in occurrences(ev.start_date, ev.end_date, interval(ev), ev.repeat_until, start, end)
    ]
    result.sort(key=_sort_key)
    return result


def current(ev: models.CalendarEvent, today: date) -> tuple[date, date, bool]:
    """Wystąpienie do pokazania na liście: trwające lub najbliższe; po końcu serii — ostatnie.

    Zwraca (początek, koniec, minione).
    """
    length = ev.end_date - ev.start_date
    rec = interval(ev)
    start = next_occurrence(ev.start_date, rec, ev.repeat_until, today - length)
    if start is not None:
        return start, start + length, False
    if rec is None:
        return ev.start_date, ev.end_date, True
    last = occurrences(ev.start_date, ev.end_date, rec, ev.repeat_until, ev.start_date, ev.repeat_until)[-1]
    return *last, True


def next_start(ev: models.CalendarEvent, since: date) -> date | None:
    """Najbliższy początek wystąpienia w dniu `since` lub później (termin przypomnienia)."""
    return next_occurrence(ev.start_date, interval(ev), ev.repeat_until, since)


def with_reminders(db: Session, since: date) -> list[tuple[models.CalendarEvent, date]]:
    """Wydarzenia z przypomnieniem i ich najbliższy początek w dniu `since` lub później."""
    rows = db.scalars(
        select(models.CalendarEvent).where(
            models.CalendarEvent.reminder_days.is_not(None),
            or_(models.CalendarEvent.recurrence.is_not(None), models.CalendarEvent.start_date >= since),
        )
    )
    return [(ev, due) for ev in rows if (due := next_start(ev, since)) is not None]
