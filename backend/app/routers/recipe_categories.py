"""Kategorie przepisów: lista z liczbą przepisów, dodawanie, edycja, usuwanie pustych."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..schemas.recipes import RecipeCategoryIn, RecipeCategoryOut, RecipeCategoryUpdate
from ..text import normalize_key, slugify

router = APIRouter(prefix="/api/recipe-categories", tags=["recipes"])


def find_category(db: Session, key: str) -> models.RecipeCategory | None:
    return db.scalar(select(models.RecipeCategory).where(models.RecipeCategory.key == key))


def get_category(db: Session, key: str) -> models.RecipeCategory:
    category = find_category(db, key)
    if category is None:
        raise HTTPException(404, "Nie znaleziono kategorii")
    return category


def _recipe_counts(db: Session) -> dict[int, int]:
    rows = db.execute(select(models.Recipe.category_id, func.count()).group_by(models.Recipe.category_id))
    return dict(rows.all())


def _out(category: models.RecipeCategory, counts: dict[int, int]) -> RecipeCategoryOut:
    return RecipeCategoryOut(
        key=category.key, label=category.label, emoji=category.emoji, recipes=counts.get(category.id, 0)
    )


def _ensure_label_free(db: Session, label: str, exclude_id: int | None = None) -> None:
    other = db.scalar(select(models.RecipeCategory).where(models.RecipeCategory.label_key == normalize_key(label)))
    if other is not None and other.id != exclude_id:
        raise HTTPException(409, f"Kategoria „{other.label}” już istnieje")


def _unique_key(db: Session, label: str) -> str:
    taken = set(db.scalars(select(models.RecipeCategory.key)))
    key = base = slugify(label)
    n = 2
    while key in taken:
        key, n = f"{base}_{n}", n + 1
    return key


@router.get("", response_model=list[RecipeCategoryOut])
def list_categories(db: Session = Depends(get_db)):
    counts = _recipe_counts(db)
    categories = db.scalars(
        select(models.RecipeCategory).order_by(models.RecipeCategory.position, models.RecipeCategory.id)
    )
    return [_out(c, counts) for c in categories]


@router.post("", response_model=RecipeCategoryOut, status_code=201)
def add_category(payload: RecipeCategoryIn, db: Session = Depends(get_db)):
    _ensure_label_free(db, payload.label)
    last = db.scalar(select(func.max(models.RecipeCategory.position)))
    category = models.RecipeCategory(
        key=_unique_key(db, payload.label),
        label=payload.label,
        emoji=payload.emoji,
        position=(last if last is not None else -1) + 1,
    )
    db.add(category)
    db.commit()
    return _out(category, {})


@router.patch("/{key}", response_model=RecipeCategoryOut)
def update_category(key: str, payload: RecipeCategoryUpdate, db: Session = Depends(get_db)):
    category = get_category(db, key)
    if payload.label is not None:
        _ensure_label_free(db, payload.label, exclude_id=category.id)
        category.label = payload.label
    if payload.emoji is not None:
        category.emoji = payload.emoji
    db.commit()
    return _out(category, _recipe_counts(db))


@router.delete("/{key}", status_code=204)
def delete_category(key: str, db: Session = Depends(get_db)):
    category = get_category(db, key)
    if _recipe_counts(db).get(category.id):
        raise HTTPException(409, "W tej kategorii są przepisy — przenieś je najpierw do innej kategorii")
    db.delete(category)
    db.commit()
