"""Baza produktów (podpowiedzi) — edycja przez administratora."""

from pydantic import BaseModel

from ..constants import DEFAULT_CATEGORY
from .common import ShoppingCategory
from .shopping import KnownProductOut, ProductName


class AdminProductOut(KnownProductOut):
    uses: int


class AdminProductCreate(BaseModel):
    name: ProductName
    category: ShoppingCategory = DEFAULT_CATEGORY


class AdminProductUpdate(BaseModel):
    name: ProductName | None = None
    category: ShoppingCategory | None = None
