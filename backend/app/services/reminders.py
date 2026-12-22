"""Przypomnienia (paski w aplikacji) i plan powiadomień systemowych na telefon."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..constants import NO_PERSON_COLOR, PERSON_COLORS
from ..schedule import format_date
from ..schemas.common import ItemKind
from ..schemas.reminders import NotificationOut, ReminderOut
from . import chores

NOTIFY_AT = time(9, 0)  # o tej godzinie przychodzą powiadomienia
NOTIFY_HORIZON_DAYS = 60
# Stałe identyfikatory: telefon podmienia całą listę przy każdej synchronizacji.
NOTIFY_ID_CHORE_DUE = 100_000
NOTIFY_ID_CHORE_REMINDER = 200_000
NOTIFY_ID_EVENT_REMINDER = 300_000

DismissKey = tuple[ItemKind, int, date]


def dismissed(db: Session, user: models.User) -> set[DismissKey]:
    """Przypomnienia zamknięte przez użytkownika: (rodzaj, id, termin)."""
    rows = db.scalars(select(models.ReminderDismissal).where(models.ReminderDismissal.user_id == user.id))
    return {
        ("chore", d.chore_id, d.due_date) if d.chore_id is not None else ("event", d.event_id, d.due_date) for d in rows
    }


def _days_phrase(days: int) -> str:
    if days == 0:
        return "Dziś"
    if days == 1:
        return "Jutro"
    return f"Za {days} dni"


def subtitle(due: date, today: date, at: time | None = None) -> str:
    text = f"{_days_phrase((due - today).days)}, {format_date(due)}"
    return f"{text}, {at:%H:%M}" if at else text


def person_color(person: str | None) -> str:
    return PERSON_COLORS.get(person, NO_PERSON_COLOR)


def _events_with_reminders(db: Session, since: date) -> list[models.CalendarEvent]:
    return list(
        db.scalars(
            select(models.CalendarEvent).where(
                models.CalendarEvent.reminder_days.is_not(None), models.CalendarEvent.start_date >= since
            )
        )
    )


def reminders(db: Session, user: models.User, today: date) -> list[ReminderOut]:
    """Przypomnienia od N dni przed terminem do dnia terminu (włącznie), bez zamkniętych przez użytkownika."""
    closed = dismissed(db, user)
    result: list[ReminderOut] = []
    for ev in _events_with_reminders(db, today):
        due = ev.start_date
        if (due - today).days <= ev.reminder_days and ("event", ev.id, due) not in closed:
            result.append(
                ReminderOut(
                    kind="event",
                    id=ev.id,
                    title=ev.title,
                    subtitle=subtitle(due, today, ev.start_time),
                    color=person_color(ev.person),
                    date=due,
                )
            )
    for item in chores.with_status(db, today):
        chore, due = item.chore, item.status.due_date
        # Po terminie pokazuje się czerwony alert, więc przypomnienie znika.
        if not chore.reminder_days or due is None or item.status.overdue:
            continue
        if 0 <= (due - today).days <= chore.reminder_days and ("chore", chore.id, due) not in closed:
            result.append(
                ReminderOut(
                    kind="chore",
                    id=chore.id,
                    title=chore.name,
                    subtitle=subtitle(due, today),
                    color=person_color(chore.person),
                    date=due,
                )
            )
    result.sort(key=lambda r: r.date)
    return result


def _notify_at(day: date, tz) -> datetime:
    return datetime.combine(day, NOTIFY_AT, tz)


def notifications(db: Session, user: models.User, now: datetime) -> list[NotificationOut]:
    """Plan powiadomień systemowych dla telefonu zalogowanego użytkownika.

    - czynność niewykonana: w dniu terminu o 9:00 (po terminie: najbliższa 9:00),
    - przypomnienie (czynność lub wydarzenie): N dni przed terminem o 9:00.
    Przypomnienia, których okno już trwa, są widoczne w aplikacji, więc ich nie planujemy.
    """
    tz = now.tzinfo
    today = now.date()
    horizon = today + timedelta(days=NOTIFY_HORIZON_DAYS)
    next_slot = _notify_at(today, tz)
    if next_slot <= now:
        next_slot = _notify_at(today + timedelta(days=1), tz)
    closed = dismissed(db, user)
    result: list[NotificationOut] = []

    def remind(kind: ItemKind, base_id: int, item_id: int, title: str, due: date, days: int, at_time=None):
        remind_day = due - timedelta(days=days)
        at = _notify_at(remind_day, tz)
        if at > now and remind_day <= horizon and (kind, item_id, due) not in closed:
            result.append(
                NotificationOut(
                    id=base_id + item_id, title=f"🔔 {title}", body=subtitle(due, remind_day, at_time), at=at
                )
            )

    for item in chores.with_status(db, today):
        chore, st = item.chore, item.status
        if st.due_date is None:
            continue  # jednorazowa bez terminu — nie ma kiedy przypominać
        if not st.done and st.due_date <= horizon:
            at = max(_notify_at(st.due_date, tz), next_slot)
            body = st.alert_subtitle if st.overdue or st.due_date < at.date() else "Termin: dziś"
            result.append(NotificationOut(id=NOTIFY_ID_CHORE_DUE + chore.id, title=st.alert_title, body=body, at=at))
        if chore.reminder_days and not st.overdue:
            remind("chore", NOTIFY_ID_CHORE_REMINDER, chore.id, chore.name, st.due_date, chore.reminder_days)

    for ev in _events_with_reminders(db, today + timedelta(days=1)):
        remind("event", NOTIFY_ID_EVENT_REMINDER, ev.id, ev.title, ev.start_date, ev.reminder_days, ev.start_time)

    result.sort(key=lambda n: n.at)
    return result
