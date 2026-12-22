"""Czynności: stan względem dzisiejszej daty, wspólny dla listy, alertów, przypomnień, powiadomień i kalendarza."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import models
from ..constants import INTERVALS
from ..schedule import ChoreStatus, chore_status
from ..schemas.chores import ChoreOut


def status(chore: models.Chore, today: date) -> ChoreStatus:
    return chore_status(
        chore.name, INTERVALS[chore.interval], chore.last_done, chore.created_on, today, chore.due_override
    )


def to_out(chore: models.Chore, today: date) -> ChoreOut:
    st = status(chore, today)
    return ChoreOut(
        id=chore.id,
        name=chore.name,
        interval=chore.interval,
        interval_label=INTERVALS[chore.interval].label,
        last_done=chore.last_done,
        due_manual=chore.due_override is not None,
        person=chore.person,
        in_calendar=chore.in_calendar,
        reminder_days=chore.reminder_days,
        due_date=st.due_date,
        done=st.done,
        overdue=st.overdue,
    )


def all_chores(db: Session) -> list[models.Chore]:
    return list(db.scalars(select(models.Chore).options(selectinload(models.Chore.logs)).order_by(models.Chore.id)))


@dataclass(frozen=True)
class ChoreWithStatus:
    chore: models.Chore
    status: ChoreStatus


def with_status(db: Session, today: date) -> Iterator[ChoreWithStatus]:
    for chore in all_chores(db):
        yield ChoreWithStatus(chore, status(chore, today))
