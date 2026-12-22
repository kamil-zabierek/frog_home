"""Przepisy: lista, dodawanie, edycja (także zdjęcia), usuwanie i zdjęcie przepisu."""

import base64
import binascii
import re

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db, get_or_404
from ..schemas.recipes import RecipeIn, RecipeOut
from .recipe_categories import find_category

router = APIRouter(prefix="/api/recipes", tags=["recipes"])

NOT_FOUND = "Nie znaleziono przepisu"
MAX_IMAGE_BYTES = 4 * 1024 * 1024
IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
DATA_URL = re.compile(r"^data:(image/[a-z+.-]+);base64,(.+)$", re.S)


def _out(r: models.Recipe) -> RecipeOut:
    return RecipeOut(
        id=r.id,
        title=r.title,
        category=r.category.key,
        servings=r.servings,
        source=r.source,
        ingredients=r.ingredients,
        steps=r.steps,
        has_image=r.image is not None,
        image_version=r.image_version,
    )


def _decode_image(data_url: str) -> tuple[bytes, str]:
    match = DATA_URL.match(data_url)
    if not match or match.group(1) not in IMAGE_TYPES:
        raise HTTPException(422, "Zdjęcie musi być w formacie JPG, PNG lub WebP")
    try:
        data = base64.b64decode(match.group(2), validate=True)
    except binascii.Error:
        raise HTTPException(422, "Uszkodzony plik zdjęcia") from None
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Zdjęcie jest za duże (maks. 4 MB)")
    return data, match.group(1)


def _apply(db: Session, recipe: models.Recipe, payload: RecipeIn) -> None:
    recipe.title = payload.title
    category = find_category(db, payload.category)
    if category is None:
        raise HTTPException(422, f"Nieznana kategoria: {payload.category}")
    recipe.category = category
    recipe.servings = payload.servings
    recipe.source = payload.source
    recipe.ingredients = payload.ingredients
    recipe.steps = payload.steps
    if payload.image is None:
        return
    if payload.image == "":
        recipe.image, recipe.image_type = None, None
    else:
        recipe.image, recipe.image_type = _decode_image(payload.image)
    recipe.image_version += 1


@router.get("", response_model=list[RecipeOut])
def list_recipes(db: Session = Depends(get_db)):
    recipes = db.scalars(select(models.Recipe)).all()
    return [_out(r) for r in sorted(recipes, key=lambda r: r.title.lower())]


@router.post("", response_model=RecipeOut, status_code=201)
def add_recipe(payload: RecipeIn, db: Session = Depends(get_db)):
    recipe = models.Recipe(image_version=0)
    _apply(db, recipe, payload)
    db.add(recipe)
    db.commit()
    return _out(recipe)


@router.put("/{recipe_id}", response_model=RecipeOut)
def update_recipe(recipe_id: int, payload: RecipeIn, db: Session = Depends(get_db)):
    recipe = get_or_404(db, models.Recipe, recipe_id, NOT_FOUND)
    _apply(db, recipe, payload)
    db.commit()
    return _out(recipe)


@router.delete("/{recipe_id}", status_code=204)
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, models.Recipe, recipe_id, NOT_FOUND))
    db.commit()


@router.get("/{recipe_id}/image")
def recipe_image(recipe_id: int, db: Session = Depends(get_db)):
    recipe = get_or_404(db, models.Recipe, recipe_id, NOT_FOUND)
    if recipe.image is None:
        raise HTTPException(404, "Przepis nie ma zdjęcia")
    # Adres zawiera ?v=<image_version>, więc obrazek można długo trzymać w pamięci podręcznej.
    return Response(
        recipe.image,
        media_type=recipe.image_type,
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )
