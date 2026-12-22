from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Chore

DEFAULT_CHORES = [
    ("Sprzątanie łazienki", "biweekly"),
    ("Czyszczenie wentylacji", "bimonthly"),
    ("Czyszczenie suszarki", "quarterly"),
    ("Czyszczenie zmywarki", "quarterly"),
    ("Płatność za przedszkole", "by_day_5"),
    ("Płatność za żłobek", "by_day_5"),
]


def seed(db: Session, today: date) -> None:
    if db.scalar(select(Chore.id).limit(1)) is not None:
        return
    for name, interval in DEFAULT_CHORES:
        db.add(Chore(name=name, interval=interval, created_on=today))
    db.commit()
