from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .default_products import DEFAULT_PRODUCTS
from .models import AppFlag, Chore, KnownProduct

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


PRODUCTS_FLAG = "default_products_v1"


def seed_products(db: Session) -> None:
    """Wgrywa popularne produkty do podpowiedzi — tylko raz na bazę.

    Dzięki fladze produkt „zapomniany” przez użytkownika nie wraca po restarcie.
    Istniejących (zapamiętanych wcześniej) nie nadpisuje.
    """
    if db.get(AppFlag, PRODUCTS_FLAG) is not None:
        return
    known = set(db.scalars(select(KnownProduct.name_key)))
    for category, names in DEFAULT_PRODUCTS.items():
        for name in names:
            key = name.lower()
            if key not in known:
                known.add(key)
                db.add(KnownProduct(name_key=key, name=name, category=category, uses=0))
    db.add(AppFlag(key=PRODUCTS_FLAG))
    db.commit()
