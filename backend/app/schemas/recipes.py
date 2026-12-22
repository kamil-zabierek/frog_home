from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from .common import text


def _drop_empty(lines: list[str]) -> list[str]:
    return [line.strip() for line in lines if line.strip()]


def _empty_to_none(value: str | None) -> str | None:
    return value or None


Lines = Annotated[list[str], AfterValidator(_drop_empty)]


def optional_text(max_length: int):
    """Tekst opcjonalny: same spacje = brak wartości."""
    return Annotated[text(max_length, min_length=0) | None, AfterValidator(_empty_to_none)]


class RecipeIn(BaseModel):
    title: text(200)
    category: str  # klucz kategorii
    servings: optional_text(60) = None
    source: optional_text(500) = None
    ingredients: Lines = []
    steps: Lines = []
    # None = bez zmian, "" = usuń zdjęcie, "data:image/…;base64,…" = nowe zdjęcie.
    image: str | None = None


class RecipeOut(BaseModel):
    id: int
    title: str
    category: str  # klucz kategorii
    servings: str | None
    source: str | None
    ingredients: list[str]
    steps: list[str]
    has_image: bool
    image_version: int


class RecipeCategoryIn(BaseModel):
    label: text(80)
    emoji: text(16)


class RecipeCategoryUpdate(BaseModel):
    label: text(80) | None = None
    emoji: text(16) | None = None


class RecipeCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    label: str
    emoji: str
    recipes: int  # ile przepisów jest w kategorii (kategorii z przepisami nie można usunąć)
