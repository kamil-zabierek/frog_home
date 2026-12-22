from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .default_products import ADDED_V3, ADDED_V4, DEFAULT_PRODUCTS, RENAMED_V3
from .models import AppFlag, CategoryOrder, Chore, KnownProduct, ShoppingItem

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


CATEGORIES_V2_FLAG = "categories_v2"

# Produkty z „Inne”, które od wersji 2 mają własne kategorie: dokładne nazwy domyślne
# oraz fragmenty nazw, żeby złapać też produkty wpisane ręcznie (np. „Sól morska”).
_V2_TARGETS = {
    "konserwy": ("ketchup", "musztard", "majonez", "dżem", "miód", "krem czekoladowy",
                 "masło orzechowe", "słoik", "w puszce", "konfitur", "powidła", "chrzan"),
    "przyprawy": ("sól", "pieprz", "papryka słodka", "papryka ostra", "papryka mielona", "przyprawa", "bulion", "oregano", "bazylia",
                  "majeranek", "liść laurowy", "ziele angielskie", "cynamon", "kurkuma", "curry"),
}
# Nowe nazwy w DEFAULT_PRODUCTS dodane razem z kategoriami (bazy sprzed zmiany ich nie mają).
_V2_NEW_PRODUCTS = {
    "konserwy": ["Chrzan", "Powidła śliwkowe", "Ćwikła", "Papryka konserwowa"],
    "przyprawy": [n for n in DEFAULT_PRODUCTS["przyprawy"]
                  if n not in ("Sól", "Pieprz", "Papryka słodka mielona", "Bulion w kostkach")
                  and n not in ADDED_V3["przyprawy"]],
}


def _v2_category(name: str) -> str | None:
    key = name.strip().lower()
    for category, words in _V2_TARGETS.items():
        if any(w in key for w in words):
            return category
    return None


def migrate_categories_v2(db: Session) -> None:
    """Jednorazowo: „Konserwy i słoiki” + nowa „Przyprawy” — przenosi pasujące produkty z „Inne”."""
    if db.get(AppFlag, CATEGORIES_V2_FLAG) is not None:
        return
    # Tylko z „Inne”: produktów, którym ktoś sam ustawił kategorię, nie ruszamy.
    for row in [*db.scalars(select(KnownProduct).where(KnownProduct.category == "inne")),
                *db.scalars(select(ShoppingItem).where(ShoppingItem.category == "inne"))]:
        target = _v2_category(row.name)
        if target:
            row.category = target

    known = set(db.scalars(select(KnownProduct.name_key)))
    for category, names in _V2_NEW_PRODUCTS.items():
        for name in names:
            if name.lower() not in known:
                db.add(KnownProduct(name_key=name.lower(), name=name, category=category, uses=0))

    # Własna kolejność kategorii: „Przyprawy” zaraz po konserwach, a nie na końcu.
    _insert_category_after(db, "przyprawy", "konserwy")

    db.add(AppFlag(key=CATEGORIES_V2_FLAG))
    db.commit()


def _insert_category_after(db: Session, key: str, after_key: str) -> None:
    """W zapisanej (własnej) kolejności kategorii wstawia nową kategorię za wskazaną."""
    order = {row.key: row for row in db.scalars(select(CategoryOrder))}
    if not order or key in order or after_key not in order:
        return
    after = order[after_key].position
    for row in order.values():
        if row.position > after:
            row.position += 1
    db.add(CategoryOrder(key=key, position=after + 1))
    db.flush()


CATEGORIES_V3_FLAG = "categories_v3"


def _is_oil_or_sauce(name: str) -> bool:
    key = name.strip().lower()
    return key.startswith(("sos ", "olej", "oliwa", "ocet"))


def migrate_categories_v3(db: Session) -> None:
    """Jednorazowo: „Oleje i sosy”, po 20 nowych podpowiedzi w kategoriach, „Makaron …” w nazwach."""
    if db.get(AppFlag, CATEGORIES_V3_FLAG) is not None:
        return
    known = {p.name_key: p for p in db.scalars(select(KnownProduct))}

    # Oleje, octy i sosy z „Inne” (ręcznie ustawionych kategorii nie ruszamy).
    for row in [*known.values(), *db.scalars(select(ShoppingItem).where(ShoppingItem.category == "inne"))]:
        if row.category == "inne" and _is_oil_or_sauce(row.name):
            row.category = "oleje"

    # Jawny przedrostek „Makaron” — w podpowiedziach i na liście zakupów.
    for old, new in RENAMED_V3.items():
        product = known.get(old.lower())
        if product is not None and new.lower() not in known:
            product.name, product.name_key = new, new.lower()
            known[new.lower()] = known.pop(old.lower())
    renamed = {old.lower(): new for old, new in RENAMED_V3.items()}
    for item in db.scalars(select(ShoppingItem)):
        if (new := renamed.get(item.name.strip().lower())) is not None:
            item.name = new

    for category, names in ADDED_V3.items():
        for name in names:
            if name.lower() not in known:
                known[name.lower()] = KnownProduct(name_key=name.lower(), name=name, category=category, uses=0)
                db.add(known[name.lower()])

    _insert_category_after(db, "oleje", "przyprawy")
    db.add(AppFlag(key=CATEGORIES_V3_FLAG))
    db.commit()


PRODUCTS_V4_FLAG = "products_v4"


def migrate_products_v4(db: Session) -> None:
    """Jednorazowo: kolejne po 20 podpowiedzi w każdej kategorii (usunięte wcześniej nie wracają)."""
    if db.get(AppFlag, PRODUCTS_V4_FLAG) is not None:
        return
    known = set(db.scalars(select(KnownProduct.name_key)))
    for category, names in ADDED_V4.items():
        for name in names:
            if name.lower() not in known:
                known.add(name.lower())
                db.add(KnownProduct(name_key=name.lower(), name=name, category=category, uses=0))
    db.add(AppFlag(key=PRODUCTS_V4_FLAG))
    db.commit()
