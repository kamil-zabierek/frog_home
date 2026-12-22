"""Logowanie, wylogowanie, zmiana własnej nazwy i hasła."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..schemas.auth import LoginIn, PasswordIn, UsernameIn, UserOut
from ..security import (
    current_user,
    end_other_sessions,
    end_session,
    find_user,
    hash_password,
    start_session,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def ensure_username_free(db: Session, username: str, exclude_id: int | None = None) -> None:
    other = find_user(db, username)
    if other is not None and other.id != exclude_id:
        raise HTTPException(409, f"Użytkownik „{username}” już istnieje")


@router.post("/login", response_model=UserOut)
def login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = find_user(db, payload.username)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Nieprawidłowy login lub hasło")
    start_session(db, response, user)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    end_session(db, request, response)


@router.get("/me", response_model=UserOut)
def me(user: models.User = Depends(current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def rename(payload: UsernameIn, user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_username_free(db, payload.username, exclude_id=user.id)
    user.username = payload.username
    db.commit()
    return user


@router.post("/password", status_code=204)
def change_password(
    payload: PasswordIn,
    request: Request,
    user: models.User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(400, "Obecne hasło jest nieprawidłowe")
    user.password_hash = hash_password(payload.new_password)
    # Wylogowanie z innych urządzeń; bieżąca sesja zostaje.
    end_other_sessions(db, request, user)
    db.commit()
