"""Pierwsze uruchomienie: pusta tabela dostaje dane startowe z app/data/*.json (czynności nie — dodaje się je w aplikacji).

Tabeli, w której już coś jest, nie ruszamy — pliki JSON to stan początkowy, nie migracje.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .auth import hash_password
from .constants import load_json

# Administrator tworzony na pustej bazie; nazwę i hasło zmienia się w aplikacji, kolejne konta w panelu ⚙️.
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin"


def _is_empty(db: Session, model) -> bool:
    return db.scalar(select(model).limit(1)) is None


def _admin() -> list[models.User]:
    return [models.User(username=DEFAULT_USERNAME, password_hash=hash_password(DEFAULT_PASSWORD), is_admin=True)]


def _products() -> list[models.KnownProduct]:
    return [
        models.KnownProduct(name_key=name.lower(), name=name, category=category, uses=0)
        for category, names in load_json("products.json").items()
        for name in names
    ]


def _recipe_categories() -> list[models.RecipeCategory]:
    return [
        models.RecipeCategory(key=c["key"], label=c["label"], emoji=c["emoji"], position=i)
        for i, c in enumerate(load_json("recipe_categories.json"))
    ]


def _recipes() -> list[models.Recipe]:
    return [models.Recipe(image_version=0, **r) for r in load_json("recipes.json")]


def seed(db: Session) -> None:
    seeds = [
        (models.User, _admin),
        (models.KnownProduct, _products),
        (models.RecipeCategory, _recipe_categories),
        (models.Recipe, _recipes),
    ]
    for model, rows in seeds:
        if _is_empty(db, model):
            db.add_all(rows())
    db.commit()
