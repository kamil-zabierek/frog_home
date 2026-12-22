"""Kalendarz: wydarzenia oraz terminy czynności oznaczonych „w kalendarzu”."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..clock import get_today
from ..constants import CALENDAR_PEOPLE, INTERVALS
from ..database import get_db, get_or_404
from ..schemas.calendar import EventIn, EventOut
from ..services import chores

router = APIRouter(prefix="/api", tags=["calendar"])

NOT_FOUND = "Nie znaleziono wydarzenia"


@router.get("/calendar/people")
def calendar_people():
    return CALENDAR_PEOPLE


def _events_between(db: Session, start: date, end: date) -> list[models.CalendarEvent]:
    return list(
        db.scalars(
            select(models.CalendarEvent)
            .where(models.CalendarEvent.start_date <= end, models.CalendarEvent.end_date >= start)
            .order_by(
                models.CalendarEvent.start_date,
                # Całodniowe (bez godziny) najpierw, potem wg godziny.
                models.CalendarEvent.start_time.is_not(None),
                models.CalendarEvent.start_time,
                models.CalendarEvent.id,
            )
        )
    )


@router.get("/events", response_model=list[EventOut])
def list_events(start: date, end: date, db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Wydarzenia zahaczające o przedział [start, end] oraz terminy czynności „w kalendarzu”."""
    if end < start:
        raise HTTPException(422, "Koniec przedziału przed początkiem")
    result = [EventOut.model_validate(ev) for ev in _events_between(db, start, end)]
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


def _apply(event: models.CalendarEvent, payload: EventIn) -> None:
    for field in EventIn.model_fields:
        setattr(event, field, getattr(payload, field))


@router.post("/events", response_model=EventOut, status_code=201)
def add_event(payload: EventIn, db: Session = Depends(get_db)):
    event = models.CalendarEvent()
    _apply(event, payload)
    db.add(event)
    db.commit()
    return event


@router.put("/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventIn, db: Session = Depends(get_db)):
    event = get_or_404(db, models.CalendarEvent, event_id, NOT_FOUND)
    _apply(event, payload)
    db.commit()
    return event


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    # Zamknięte przypomnienia znikają kaskadowo.
    db.delete(get_or_404(db, models.CalendarEvent, event_id, NOT_FOUND))
    db.commit()
