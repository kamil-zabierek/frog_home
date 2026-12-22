"""Przepisy i ich kategorie: lista, dodawanie, edycja (przepis także ze zdjęciem), usuwanie."""

import base64
import binascii
import re
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models
from .database import get_db

router = APIRouter(prefix="/api")

MAX_IMAGE_BYTES = 4 * 1024 * 1024
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
DATA_URL = re.compile(r"^data:(image/[a-z+.-]+);base64,(.+)$", re.S)


def _clean_lines(lines: list[str]) -> list[str]:
    return [line.strip() for line in lines if line and line.strip()]


class RecipeIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str
    servings: str | None = Field(default=None, max_length=60)
    source: str | None = Field(default=None, max_length=500)
    ingredients: list[str] = []
    steps: list[str] = []
    # None = bez zmian, "" = usuń zdjęcie, "data:image/…;base64,…" = nowe zdjęcie.
    image: str | None = None

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Tytuł nie może być pusty")
        return v.strip()

    @field_validator("servings", "source")
    @classmethod
    def _optional_text(cls, v: str | None) -> str | None:
        return v.strip() or None if v is not None else None

    @field_validator("ingredients", "steps")
    @classmethod
    def _lines(cls, v: list[str]) -> list[str]:
        return _clean_lines(v)


class RecipeOut(BaseModel):
    id: int
    title: str
    category: str
    servings: str | None
    source: str | None
    ingredients: list[str]
    steps: list[str]
    has_image: bool
    image_version: int


def _out(r: models.Recipe) -> RecipeOut:
    return RecipeOut(
        id=r.id, title=r.title, category=r.category, servings=r.servings, source=r.source,
        ingredients=r.ingredients or [], steps=r.steps or [],
        has_image=r.image is not None, image_version=r.image_version or 0,
    )


def _apply(recipe: models.Recipe, payload: RecipeIn) -> None:
    recipe.title = payload.title
    recipe.category = payload.category
    recipe.servings = payload.servings
    recipe.source = payload.source
    recipe.ingredients = payload.ingredients
    recipe.steps = payload.steps
    if payload.image is None:
        return
    if payload.image == "":
        recipe.image, recipe.image_type = None, None
    else:
        match = DATA_URL.match(payload.image)
        if not match or match.group(1) not in IMAGE_TYPES:
            raise HTTPException(422, "Zdjęcie musi być w formacie JPG, PNG lub WebP")
        try:
            data = base64.b64decode(match.group(2), validate=True)
        except binascii.Error:
            raise HTTPException(422, "Uszkodzony plik zdjęcia") from None
        if len(data) > MAX_IMAGE_BYTES:
            raise HTTPException(413, "Zdjęcie jest za duże (maks. 4 MB)")
        recipe.image, recipe.image_type = data, match.group(1)
    recipe.image_version = (recipe.image_version or 0) + 1


def _get(db: Session, recipe_id: int) -> models.Recipe:
    recipe = db.get(models.Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(404, "Nie znaleziono przepisu")
    return recipe


# ---------- Kategorie ----------


def _strip_required(v: str | None) -> str | None:
    if v is not None and not v.strip():
        raise ValueError("Pole nie może być puste")
    return v.strip() if v is not None else None


class RecipeCategoryIn(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    emoji: str = Field(min_length=1, max_length=16)

    _strip = field_validator("label", "emoji")(_strip_required)


class RecipeCategoryUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=80)
    emoji: str | None = Field(default=None, min_length=1, max_length=16)

    _strip = field_validator("label", "emoji")(_strip_required)


class RecipeCategoryOut(BaseModel):
    key: str
    label: str
    emoji: str
    recipes: int  # ile przepisów jest w kategorii (kategorię z przepisami trudno usunąć)


# Polskie litery, których NFKD nie rozkłada na literę + znak diakrytyczny.
_PL = str.maketrans({"ł": "l", "Ł": "L"})


def _slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.translate(_PL)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_")[:30] or "kategoria"


def _categories(db: Session) -> list[models.RecipeCategory]:
    return list(db.scalars(select(models.RecipeCategory).order_by(models.RecipeCategory.position, models.RecipeCategory.id)))


def _category_out(db: Session, category: models.RecipeCategory) -> RecipeCategoryOut:
    count = db.scalar(select(func.count()).select_from(models.Recipe).where(models.Recipe.category == category.key))
    return RecipeCategoryOut(key=category.key, label=category.label, emoji=category.emoji, recipes=count)


def _get_category(db: Session, key: str) -> models.RecipeCategory:
    category = db.scalar(select(models.RecipeCategory).where(models.RecipeCategory.key == key))
    if category is None:
        raise HTTPException(404, "Nie znaleziono kategorii")
    return category


def _check_label_free(db: Session, label: str, exclude_id: int | None = None) -> None:
    # Porównanie w Pythonie: lower() w SQLite nie obsługuje polskich znaków.
    for other in _categories(db):
        if other.id != exclude_id and other.label.lower() == label.lower():
            raise HTTPException(409, f"Kategoria „{other.label}” już istnieje")


def _check_category(db: Session, key: str) -> None:
    if db.scalar(select(models.RecipeCategory.id).where(models.RecipeCategory.key == key)) is None:
        raise HTTPException(422, f"Nieznana kategoria: {key}")


@router.get("/recipe-categories", response_model=list[RecipeCategoryOut])
def recipe_categories(db: Session = Depends(get_db)):
    return [_category_out(db, c) for c in _categories(db)]


@router.post("/recipe-categories", response_model=RecipeCategoryOut, status_code=201)
def add_recipe_category(payload: RecipeCategoryIn, db: Session = Depends(get_db)):
    _check_label_free(db, payload.label)
    existing = _categories(db)
    keys = {c.key for c in existing}
    key = base = _slug(payload.label)
    n = 2
    while key in keys:
        key, n = f"{base}_{n}", n + 1
    position = max((c.position for c in existing), default=-1) + 1
    category = models.RecipeCategory(key=key, label=payload.label, emoji=payload.emoji, position=position)
    db.add(category)
    db.commit()
    return _category_out(db, category)


@router.patch("/recipe-categories/{key}", response_model=RecipeCategoryOut)
def update_recipe_category(key: str, payload: RecipeCategoryUpdate, db: Session = Depends(get_db)):
    category = _get_category(db, key)
    if payload.label is not None:
        _check_label_free(db, payload.label, exclude_id=category.id)
        category.label = payload.label
    if payload.emoji is not None:
        category.emoji = payload.emoji
    db.commit()
    return _category_out(db, category)


@router.delete("/recipe-categories/{key}", status_code=204)
def delete_recipe_category(key: str, db: Session = Depends(get_db)):
    category = _get_category(db, key)
    if _category_out(db, category).recipes:
        raise HTTPException(409, "W tej kategorii są przepisy — przenieś je najpierw do innej kategorii")
    db.delete(category)
    db.commit()


# ---------- Przepisy ----------


@router.get("/recipes", response_model=list[RecipeOut])
def list_recipes(db: Session = Depends(get_db)):
    recipes = db.scalars(select(models.Recipe)).all()
    return [_out(r) for r in sorted(recipes, key=lambda r: r.title.lower())]


@router.post("/recipes", response_model=RecipeOut, status_code=201)
def add_recipe(payload: RecipeIn, db: Session = Depends(get_db)):
    _check_category(db, payload.category)
    recipe = models.Recipe(image_version=0)
    _apply(recipe, payload)
    db.add(recipe)
    db.commit()
    return _out(recipe)


@router.put("/recipes/{recipe_id}", response_model=RecipeOut)
def update_recipe(recipe_id: int, payload: RecipeIn, db: Session = Depends(get_db)):
    recipe = _get(db, recipe_id)
    _check_category(db, payload.category)
    _apply(recipe, payload)
    db.commit()
    return _out(recipe)


@router.delete("/recipes/{recipe_id}", status_code=204)
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, recipe_id))
    db.commit()


@router.get("/recipes/{recipe_id}/image")
def recipe_image(recipe_id: int, db: Session = Depends(get_db)):
    recipe = _get(db, recipe_id)
    if recipe.image is None:
        raise HTTPException(404, "Przepis nie ma zdjęcia")
    # Adres zawiera ?v=<image_version>, więc obrazek można długo trzymać w pamięci podręcznej.
    return Response(recipe.image, media_type=recipe.image_type,
                    headers={"Cache-Control": "private, max-age=31536000, immutable"})
