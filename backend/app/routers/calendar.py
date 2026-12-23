"""Kalendarz: wydarzenia (także cykliczne) oraz terminy czynności oznaczonych „w kalendarzu”."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..clock import get_today
from ..constants import CALENDAR_PEOPLE, INTERVALS, recurrence_options
from ..database import get_db, get_or_404
from ..schemas.calendar import EventIn, EventListItem, EventOut
from ..services import chores, events

router = APIRouter(prefix="/api", tags=["calendar"])

NOT_FOUND = "Nie znaleziono wydarzenia"


@router.get("/calendar/people")
def calendar_people():
    return CALENDAR_PEOPLE


@router.get("/calendar/recurrences")
def recurrences():
    """Opcje powtarzania wydarzeń (interwały okresowe czynności)."""
    return recurrence_options()


@router.get("/events", response_model=list[EventOut])
def list_events(start: date, end: date, db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Wydarzenia (wystąpienia serii cyklicznych osobno) zahaczające o przedział [start, end]
    oraz terminy czynności „w kalendarzu”."""
    if end < start:
        raise HTTPException(422, "Koniec przedziału przed początkiem")
    result = events.between(db, start, end)
    for item in chores.with_status(db, today):
        chore, due = item.chore, item.status.due_date
        if chore.in_calendar and due is not None and start <= due <= end:
            result.append(
                EventOut(
                    kind="chore",
                    id=chore.id,
                    title=chore.name,
                    person=chore.person,
                    start_date=due,
                    end_date=due,
                    start_time=None,
                    end_time=None,
                    note=INTERVALS[chore.interval].label,
                    reminder_days=chore.reminder_days,
                )
            )
    return result


@router.get("/events/list", response_model=list[EventListItem])
def event_list(db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Wszystkie wydarzenia (bez czynności), każde raz: cykliczne z najbliższym wystąpieniem.

    Posortowane wg daty tego wystąpienia; minione oznaczone `past`.
    """
    result = []
    for ev in db.scalars(select(models.CalendarEvent)):
        start, end, past = events.current(ev, today)
        result.append(EventListItem(**events.to_out(ev, start, end).model_dump(), past=past))
    result.sort(key=lambda e: (e.start_date, e.start_time is not None, e.start_time or 0, e.id))
    return result


def _apply(event: models.CalendarEvent, payload: EventIn) -> None:
    for field in EventIn.model_fields:
        setattr(event, field, getattr(payload, field))


@router.post("/events", response_model=EventOut, status_code=201)
def add_event(payload: EventIn, db: Session = Depends(get_db)):
    event = models.CalendarEvent()
    _apply(event, payload)
    db.add(event)
    db.commit()
    return events.to_out(event)


@router.put("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventIn, db: Session = Depends(get_db)):
    event = get_or_404(db, models.CalendarEvent, event_id, NOT_FOUND)
    _apply(event, payload)
    db.commit()
    return events.to_out(event)


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    # Zamknięte przypomnienia znikają kaskadowo.
    db.delete(get_or_404(db, models.CalendarEvent, event_id, NOT_FOUND))
    db.commit()
