"""Przepisy: kategorie, lista, dodawanie/edycja (z obrazem) i jednorazowe wgranie przykładowych."""

import base64
import binascii
import re

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .constants import RECIPE_CATEGORIES, RECIPE_CATEGORY_KEYS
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

    @field_validator("category")
    @classmethod
    def _category(cls, v: str) -> str:
        if v not in RECIPE_CATEGORY_KEYS:
            raise ValueError(f"Nieznana kategoria: {v}")
        return v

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


@router.get("/recipe-categories")
def recipe_categories():
    return RECIPE_CATEGORIES


@router.get("/recipes", response_model=list[RecipeOut])
def list_recipes(db: Session = Depends(get_db)):
    recipes = db.scalars(select(models.Recipe)).all()
    return [_out(r) for r in sorted(recipes, key=lambda r: r.title.lower())]


@router.post("/recipes", response_model=RecipeOut, status_code=201)
def add_recipe(payload: RecipeIn, db: Session = Depends(get_db)):
    recipe = models.Recipe(image_version=0)
    _apply(recipe, payload)
    db.add(recipe)
    db.commit()
    return _out(recipe)


@router.put("/recipes/{recipe_id}", response_model=RecipeOut)
def update_recipe(recipe_id: int, payload: RecipeIn, db: Session = Depends(get_db)):
    recipe = _get(db, recipe_id)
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


# ---------- Przykładowe przepisy (wgrywane raz na bazę) ----------
RECIPES_FLAG = "recipes_v1"

DEFAULT_RECIPES = [
    {
        "title": "Ciasto na pizzę (cienkie)",
        "category": "ciasta",
        "servings": "3 cienkie pizze",
        "source": "https://www.kwestiasmaku.com/kuchnia_wloska/pizza/pizza/przepisy.html",
        "ingredients": [
            "250 g mąki pszennej",
            "150 ml ciepłej wody",
            "25 g świeżych drożdży (albo 7 g drożdży instant)",
            "1 łyżeczka soli",
            "½ łyżeczki cukru",
            "1 łyżka oliwy z oliwek",
        ],
        "steps": [
            "Zaczyn: drożdże (w temperaturze pokojowej) rozpuść w 60 ml ciepłej wody, dodaj cukier "
            "i 3 łyżki mąki. Odstaw na 15 minut w ciepłe miejsce, aż urośnie.",
            "Resztę mąki przesiej do miski i wymieszaj z solą. Zrób dołek, wlewaj stopniowo zaczyn "
            "i pozostałą wodę, mieszając i zgarniając mąkę do środka. Na koniec dodaj oliwę.",
            "Wyrabiaj 10–15 minut (ręcznie albo mikserem z hakiem). Przykryj ściereczką "
            "i zostaw na ok. 1,5 godziny do wyrośnięcia.",
            "Krótko (1–2 minuty) przegnieć ciasto, podziel na 3 części i każdą rozwałkuj cienko, "
            "podsypując mąką. Przełóż na blachy posmarowane oliwą.",
            "Nagrzej piekarnik do maksimum (co najmniej 250 °C). Nałóż sos i dodatki.",
            "Piecz ok. 10–12 minut.",
        ],
    },
    {
        "title": "Naleśniki",
        "category": "ciasta",
        "servings": "8 sztuk",
        "source": "https://www.kwestiasmaku.com/kuchnia_polska/nalesniki/nalesniki.html",
        "ingredients": [
            "1 szklanka mąki pszennej",
            "1 szklanka mleka",
            "¾ szklanki wody (może być gazowana) albo mleka",
            "2 duże jajka (albo 3 mniejsze)",
            "szczypta soli",
            "3 łyżki oleju lub roztopionego masła",
            "na słodko: 1 łyżka cukru lub cukru wanilinowego",
        ],
        "steps": [
            "Do miski wsyp mąkę, wlej mleko i wodę. Wymieszaj trzepaczką lub krótko zmiksuj "
            "na gładkie ciasto bez grudek.",
            "Dodaj jajka, sól i olej (albo roztopione masło) i znów krótko wymieszaj.",
            "Rozgrzej patelnię. Wlej łyżką wazową niewielką porcję ciasta i obracając patelnią, "
            "rozprowadź je cienko po całym dnie.",
            "Smaż, aż spód się zrumieni i ciasto zetnie, potem przewróć łopatką i usmaż drugą stronę.",
            "Powtarzaj, aż skończy się ciasto.",
        ],
    },
]


PIZZA_FIX_FLAG = "recipes_pizza_dough_v2"


def seed_recipes(db: Session) -> None:
    if db.get(models.AppFlag, RECIPES_FLAG) is None:
        for data in DEFAULT_RECIPES:
            db.add(models.Recipe(image_version=0, **data))
        db.add(models.AppFlag(key=RECIPES_FLAG))
    # Wgrane wcześniej ciasto na pizzę trafiło do „Zapiekanek” — to ciasto, więc do „Ciast”.
    if db.get(models.AppFlag, PIZZA_FIX_FLAG) is None:
        for recipe in db.scalars(select(models.Recipe).where(
            models.Recipe.title == "Ciasto na pizzę (cienkie)", models.Recipe.category == "zapiekanki"
        )):
            recipe.category = "ciasta"
        db.add(models.AppFlag(key=PIZZA_FIX_FLAG))
    db.commit()
