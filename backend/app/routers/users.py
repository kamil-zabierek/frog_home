"""Zarządzanie użytkownikami (tylko administrator)."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db, get_or_404
from ..schemas.auth import UserOut
from ..schemas.users import AdminPasswordIn, UserCreateIn, UserUpdateIn
from ..security import end_other_sessions, hash_password, require_admin
from .auth import ensure_username_free

# Cały router tylko dla administratora; endpointy, które potrzebują jego konta, biorą je z tej samej zależności.
router = APIRouter(prefix="/api/admin/users", tags=["users"], dependencies=[Depends(require_admin)])

NOT_FOUND = "Nie znaleziono użytkownika"


def _admin_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(models.User).where(models.User.is_admin.is_(True)))


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(models.User).order_by(models.User.username_key)).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserCreateIn, db: Session = Depends(get_db)):
    ensure_username_free(db, payload.username)
    user = models.User(
        username=payload.username, password_hash=hash_password(payload.password), is_admin=payload.is_admin
    )
    db.add(user)
    db.commit()
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin),
):
    user = get_or_404(db, models.User, user_id, NOT_FOUND)
    if user.is_admin and not payload.is_admin:
        if user.id == admin.id:
            raise HTTPException(400, "Nie możesz odebrać uprawnień samemu sobie")
        if _admin_count(db) <= 1:
            raise HTTPException(400, "Musi zostać co najmniej jeden administrator")
    user.is_admin = payload.is_admin
    db.commit()
    return user


@router.post("/{user_id}/password", status_code=204)
def set_user_password(user_id: int, payload: AdminPasswordIn, request: Request, db: Session = Depends(get_db)):
    user = get_or_404(db, models.User, user_id, NOT_FOUND)
    user.password_hash = hash_password(payload.new_password)
    # Nowe hasło = wylogowanie użytkownika ze wszystkich urządzeń (poza bieżącą sesją admina).
    end_other_sessions(db, request, user)
    db.commit()


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    user = get_or_404(db, models.User, user_id, NOT_FOUND)
    if user.id == admin.id:
        raise HTTPException(400, "Nie możesz usunąć samego siebie")
    # Sesje i zamknięte przypomnienia znikają kaskadowo (klucze obce).
    db.delete(user)
    db.commit()
