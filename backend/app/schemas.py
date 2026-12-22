from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .constants import CATEGORY_KEYS, INTERVAL_KEYS


def _check_category(v: str | None) -> str | None:
    if v is not None and v not in CATEGORY_KEYS:
        raise ValueError(f"Nieznana kategoria: {v}")
    return v


def _check_interval(v: str | None) -> str | None:
    if v is not None and v not in INTERVAL_KEYS:
        raise ValueError(f"Nieznany interwał: {v}")
    return v


class ShoppingItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = "inne"

    _cat = field_validator("category")(_check_category)


class ShoppingItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = None
    bought: bool | None = None

    _cat = field_validator("category")(_check_category)


class ShoppingItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    bought: bool


class ChoreCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    interval: str

    _int = field_validator("interval")(_check_interval)


class ChoreUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    interval: str | None = None

    _int = field_validator("interval")(_check_interval)


class ChoreOut(BaseModel):
    id: int
    name: str
    interval: str
    interval_label: str
    last_done: date | None
    due_date: date
    done: bool
    overdue: bool


class AlertOut(BaseModel):
    chore_id: int
    title: str
    subtitle: str
