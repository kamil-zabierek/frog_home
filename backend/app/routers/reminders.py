"""Przypomnienia w aplikacji (per użytkownik) i plan powiadomień na telefon."""

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..clock import get_now, get_today
from ..constants import REMINDER_OPTIONS
from ..database import get_db, get_or_404
from ..schemas.common import ItemKind
from ..schemas.reminders import NotificationOut, ReminderOut
from ..security import current_user
from ..services import chores, events
from ..services import reminders as reminder_service

router = APIRouter(prefix="/api", tags=["reminders"])


@router.get("/reminder-options")
def reminder_options():
    return REMINDER_OPTIONS


@router.get("/reminders", response_model=list[ReminderOut])
def reminders(
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
    user: models.User = Depends(current_user),
):
    """„OK” zamyka przypomnienie tylko dla zalogowanego użytkownika."""
    return reminder_service.reminders(db, user, today)


@router.post("/reminders/{kind}/{item_id}/dismiss", status_code=204)
def dismiss_reminder(
    kind: ItemKind,
    item_id: int,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
    user: models.User = Depends(current_user),
):
    """Zamyka przypomnienie dla obecnego terminu — tylko dla tego użytkownika. Po zmianie terminu wraca."""
    if kind == "event":
        event = get_or_404(db, models.CalendarEvent, item_id, "Nie znaleziono wydarzenia")
        # Cykliczne: zamykamy przypomnienie o najbliższym wystąpieniu.
        due = events.next_start(event, today) or event.start_date
        target = {"event_id": item_id}
    else:
        chore = get_or_404(db, models.Chore, item_id, "Nie znaleziono czynności")
        due = chores.status(chore, today).due_date
        if due is None:
            raise HTTPException(404, "Czynność nie ma terminu")
        target = {"chore_id": item_id}
    key = {"user_id": user.id, "due_date": due, **target}
    if db.scalar(select(models.ReminderDismissal.id).filter_by(**key)) is None:
        db.add(models.ReminderDismissal(**key))
        db.commit()


@router.get("/notifications", response_model=list[NotificationOut])
def notifications(
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    user: models.User = Depends(current_user),
):
    """Plan powiadomień systemowych dla telefonu zalogowanego użytkownika."""
    return reminder_service.notifications(db, user, now)
