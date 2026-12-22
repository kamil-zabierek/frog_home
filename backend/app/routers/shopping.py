"""Lista zakupów, kolejność kategorii i podpowiedzi produktów."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import models
from ..constants import SHOPPING_CATEGORIES
from ..database import get_db, get_or_404
from ..schemas.shopping import (
    CategoryOrderIn,
    KnownProductOut,
    ShoppingItemCreate,
    ShoppingItemOut,
    ShoppingItemUpdate,
)
from ..text import normalize_key

router = APIRouter(prefix="/api", tags=["shopping"])


# ---------- Kategorie ----------


def _ordered_categories(db: Session) -> list[dict[str, str]]:
    positions = {row.key: row.position for row in db.scalars(select(models.CategoryOrder))}
    default = {c["key"]: i for i, c in enumerate(SHOPPING_CATEGORIES)}
    # Kategorie bez zapisanej pozycji (np. nowo dodane) trafiają na koniec, w domyślnej kolejności.
    return sorted(
        SHOPPING_CATEGORIES,
        key=lambda c: (c["key"] not in positions, positions.get(c["key"], 0), default[c["key"]]),
    )


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return _ordered_categories(db)


@router.put("/categories/order")
def set_category_order(payload: CategoryOrderIn, db: Session = Depends(get_db)):
    db.execute(delete(models.CategoryOrder))
    db.add_all(models.CategoryOrder(key=k, position=i) for i, k in enumerate(payload.keys))
    db.commit()
    return _ordered_categories(db)


# ---------- Podpowiedzi produktów ----------


def remember_product(db: Session, name: str, category: str, *, used: bool = True) -> None:
    """Zapamiętuje produkt (lub aktualizuje zapamiętany), żeby podpowiadać go przy wpisywaniu."""
    product = db.scalar(select(models.KnownProduct).where(models.KnownProduct.name_key == normalize_key(name)))
    if product is None:
        product = models.KnownProduct(uses=0)
        db.add(product)
    product.name = name
    product.category = category
    if used:
        product.uses += 1
        product.last_used = func.now()


@router.get("/products", response_model=list[KnownProductOut])
def list_products(db: Session = Depends(get_db)):
    """Zapamiętane produkty, najczęściej używane na początku."""
    return db.scalars(
        select(models.KnownProduct).order_by(models.KnownProduct.uses.desc(), models.KnownProduct.last_used.desc())
    ).all()


@router.delete("/products/{product_id}", status_code=204)
def forget_product(product_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, models.KnownProduct, product_id, "Nie znaleziono produktu"))
    db.commit()


# ---------- Lista zakupów ----------


def _item_by_name(db: Session, name: str) -> models.ShoppingItem | None:
    return db.scalar(select(models.ShoppingItem).where(models.ShoppingItem.name_key == normalize_key(name)))


@router.get("/shopping", response_model=list[ShoppingItemOut])
def list_shopping(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.ShoppingItem).order_by(models.ShoppingItem.bought, models.ShoppingItem.id.desc())
    ).all()


@router.post("/shopping", response_model=ShoppingItemOut, status_code=201)
def add_shopping(payload: ShoppingItemCreate, db: Session = Depends(get_db)):
    item = _item_by_name(db, payload.name)
    if item is None:
        item = models.ShoppingItem()
        db.add(item)
    elif not item.bought:
        raise HTTPException(409, f"„{item.name}” już jest na liście")
    # Kupiony wcześniej (leży w koszyku) wraca na listę zamiast tworzyć duplikat.
    item.name = payload.name
    item.category = payload.category
    item.bought = False
    remember_product(db, item.name, item.category)
    db.commit()
    return item


@router.delete("/shopping/bought", status_code=204)
def clear_bought(db: Session = Depends(get_db)):
    db.execute(delete(models.ShoppingItem).where(models.ShoppingItem.bought.is_(True)))
    db.commit()


@router.patch("/shopping/{item_id}", response_model=ShoppingItemOut)
def update_shopping(item_id: int, payload: ShoppingItemUpdate, db: Session = Depends(get_db)):
    item = get_or_404(db, models.ShoppingItem, item_id, "Nie znaleziono produktu")
    changes = payload.model_dump(exclude_none=True)
    if "name" in changes:
        other = _item_by_name(db, changes["name"])
        if other is not None and other.id != item.id:
            raise HTTPException(409, f"„{changes['name']}” już jest na liście")
    for field, value in changes.items():
        setattr(item, field, value)
    if "name" in changes or "category" in changes:
        remember_product(db, item.name, item.category, used=False)
    db.commit()
    return item


@router.delete("/shopping/{item_id}", status_code=204)
def delete_shopping(item_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, models.ShoppingItem, item_id, "Nie znaleziono produktu"))
    db.commit()
