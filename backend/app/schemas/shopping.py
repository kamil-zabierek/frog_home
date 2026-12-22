from pydantic import BaseModel, ConfigDict, field_validator

from ..constants import CATEGORY_KEYS, DEFAULT_CATEGORY
from .common import ShoppingCategory, text

ProductName = text(200)


class ShoppingItemCreate(BaseModel):
    name: ProductName
    category: ShoppingCategory = DEFAULT_CATEGORY


class ShoppingItemUpdate(BaseModel):
    name: ProductName | None = None
    category: ShoppingCategory | None = None
    bought: bool | None = None


class ShoppingItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    bought: bool


class CategoryOrderIn(BaseModel):
    keys: list[str]

    @field_validator("keys")
    @classmethod
    def _every_category_once(cls, v: list[str]) -> list[str]:
        if sorted(v) != sorted(CATEGORY_KEYS):
            raise ValueError("Lista musi zawierać każdą kategorię dokładnie raz")
        return v


class KnownProductOut(BaseModel):
    """Podpowiedź przy wpisywaniu produktu."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
