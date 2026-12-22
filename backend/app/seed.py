"""Pierwsze uruchomienie: pusta tabela dostaje dane startowe z app/data/*.json.

Czynności nie mają danych startowych — dodaje się je w aplikacji.

Tabeli, w której już coś jest, nie ruszamy — pliki JSON to stan początkowy, nie migracje.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .config import settings
from .constants import load_json
from .security import hash_password

log = logging.getLogger(__name__)


def _is_empty(db: Session, model: type[models.Base]) -> bool:
    return db.scalar(select(model).limit(1)) is None


def _seed_admin(db: Session) -> None:
    if settings.initial_admin_password == "admin":
        log.warning("Administrator z domyślnym hasłem — zmień je w aplikacji (albo ustaw INITIAL_ADMIN_PASSWORD).")
    db.add(
        models.User(
            username=settings.initial_admin_username,
            password_hash=hash_password(settings.initial_admin_password),
            is_admin=True,
        )
    )


def _seed_products(db: Session) -> None:
    db.add_all(
        models.KnownProduct(name=name, category=category, uses=0)
        for category, names in load_json("products.json").items()
        for name in names
    )


def _seed_recipe_categories(db: Session) -> None:
    db.add_all(
        models.RecipeCategory(key=c["key"], label=c["label"], emoji=c["emoji"], position=i)
        for i, c in enumerate(load_json("recipe_categories.json"))
    )


def _seed_recipes(db: Session) -> None:
    categories = {c.key: c for c in db.scalars(select(models.RecipeCategory))}
    db.add_all(
        models.Recipe(**{**r, "category": categories[r["category"]]}, image_version=0)
        for r in load_json("recipes.json")
    )


SEEDS = [
    (models.User, _seed_admin),
    (models.KnownProduct, _seed_products),
    (models.RecipeCategory, _seed_recipe_categories),
    (models.Recipe, _seed_recipes),  # po kategoriach
]


def seed(db: Session) -> None:
    for model, fill in SEEDS:
        if _is_empty(db, model):
            fill(db)
            db.flush()
    db.commit()
