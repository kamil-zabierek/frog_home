"""Baza produktów (podpowiedzi) — tylko administrator."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db, get_or_404
from ..schemas.products import AdminProductCreate, AdminProductOut, AdminProductUpdate
from ..security import require_admin
from ..text import normalize_key

router = APIRouter(prefix="/api/admin/products", tags=["products"], dependencies=[Depends(require_admin)])

NOT_FOUND = "Nie znaleziono produktu"


def _ensure_name_free(db: Session, name: str, exclude_id: int | None = None) -> None:
    other = db.scalar(select(models.KnownProduct).where(models.KnownProduct.name_key == normalize_key(name)))
    if other is not None and other.id != exclude_id:
        raise HTTPException(409, f"„{other.name}” już jest w bazie produktów")


@router.get("", response_model=list[AdminProductOut])
def list_products(db: Session = Depends(get_db)):
    """Cała baza podpowiedzi, alfabetycznie (sortowanie w Pythonie — polskie znaki)."""
    return sorted(db.scalars(select(models.KnownProduct)), key=lambda p: p.name_key)


@router.post("", response_model=AdminProductOut, status_code=201)
def add_product(payload: AdminProductCreate, db: Session = Depends(get_db)):
    _ensure_name_free(db, payload.name)
    product = models.KnownProduct(name=payload.name, category=payload.category, uses=0)
    db.add(product)
    db.commit()
    return product


@router.patch("/{product_id}", response_model=AdminProductOut)
def update_product(product_id: int, payload: AdminProductUpdate, db: Session = Depends(get_db)):
    product = get_or_404(db, models.KnownProduct, product_id, NOT_FOUND)
    if payload.name is not None:
        _ensure_name_free(db, payload.name, exclude_id=product.id)
        product.name = payload.name
    if payload.category is not None:
        product.category = payload.category
    db.commit()
    return product


@router.delete("/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, models.KnownProduct, product_id, NOT_FOUND))
    db.commit()
