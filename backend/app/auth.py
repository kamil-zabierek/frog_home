"""Logowanie: hasła (PBKDF2), sesje w ciasteczku HttpOnly, zmiana hasła."""

import hashlib
import hmac
import os
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import models
from .database import get_db

COOKIE_NAME = "frog_session"
SESSION_TTL = timedelta(days=90)  # wylogowanie po 90 dniach nieużywania
# Ustaw COOKIE_SECURE=1, gdy aplikacja działa za HTTPS.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
PBKDF2_ITERATIONS = 240_000
# Ścieżki API dostępne bez logowania.
PUBLIC_PATHS = {"/api/health", "/api/auth/login"}
# Ścieżki, które same sprawdzają logowanie (np. długie strumienie SSE: nie trzymamy
# sesji bazy przez cały czas trwania połączenia).
SELF_AUTH_PATHS = {"/api/live"}

DEFAULT_USERS = ["Kamil", "Martyna", "Dom"]
# Pierwszy administrator (gdy w bazie nie ma żadnego).
DEFAULT_ADMIN = "Kamil"

router = APIRouter(prefix="/api/auth")


# ---------- Hasła ----------


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt, digest = stored.split("$")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
    except ValueError:
        return False
    return hmac.compare_digest(candidate.hex(), digest)


def seed_users(db: Session) -> None:
    """Pierwsze uruchomienie: konta z hasłem równym loginowi (do zmiany w aplikacji)."""
    if db.scalar(select(models.User.id).limit(1)) is not None:
        return
    for name in DEFAULT_USERS:
        db.add(models.User(username=name, password_hash=hash_password(name), is_admin=name == DEFAULT_ADMIN))
    db.commit()


def ensure_admin(db: Session) -> None:
    """Bez żadnego administratora (np. baza sprzed ról) — nadaje rolę użytkownikowi DEFAULT_ADMIN."""
    if db.scalar(select(models.User.id).where(models.User.is_admin.is_(True)).limit(1)) is not None:
        return
    user = db.scalar(select(models.User).where(func.lower(models.User.username) == DEFAULT_ADMIN.lower()))
    if user is not None:
        user.is_admin = True
        db.commit()


# ---------- Sesje ----------


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    # Czas UTC bez strefy (SQLite przechowuje daty bez strefy).
    return datetime.now(UTC).replace(tzinfo=None)


def current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    token = request.cookies.get(COOKIE_NAME)
    session = db.get(models.UserSession, _token_hash(token)) if token else None
    if session is None or _now() - session.last_seen > SESSION_TTL:
        raise HTTPException(401, "Zaloguj się")
    # Odświeżamy „ostatnio widziano” najwyżej raz na godzinę, żeby nie pisać do bazy przy każdym żądaniu.
    if _now() - session.last_seen > timedelta(hours=1):
        session.last_seen = _now()
        db.commit()
    return session.user


def require_login(request: Request, db: Session = Depends(get_db)) -> None:
    """Zależność całej aplikacji: każde /api/… poza PUBLIC_PATHS wymaga zalogowania."""
    if request.url.path in PUBLIC_PATHS or request.url.path in SELF_AUTH_PATHS:
        return
    current_user(request, db)


def _start_session(db: Session, response: Response, user: models.User) -> None:
    token = secrets.token_urlsafe(32)
    db.add(models.UserSession(token_hash=_token_hash(token), user_id=user.id, last_seen=_now()))
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )


# ---------- Endpointy ----------


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=6, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_admin: bool


@router.post("/login", response_model=UserOut)
def login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(
        select(models.User).where(func.lower(models.User.username) == payload.username.strip().lower())
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Nieprawidłowy login lub hasło")
    _start_session(db, response, user)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(models.UserSession).where(models.UserSession.token_hash == _token_hash(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")


@router.get("/me", response_model=UserOut)
def me(user: models.User = Depends(current_user)):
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
    current = _token_hash(request.cookies.get(COOKIE_NAME, ""))
    db.execute(
        delete(models.UserSession).where(
            models.UserSession.user_id == user.id, models.UserSession.token_hash != current
        )
    )
    db.commit()


# ---------- Administracja użytkownikami ----------


def require_admin(user: models.User = Depends(current_user)) -> models.User:
    if not user.is_admin:
        raise HTTPException(403, "Tylko dla administratora")
    return user


admin_router = APIRouter(prefix="/api/admin/users", dependencies=[Depends(require_admin)])


class UserCreateIn(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=6, max_length=200)
    is_admin: bool = False


class UserUpdateIn(BaseModel):
    is_admin: bool


class AdminPasswordIn(BaseModel):
    new_password: str = Field(min_length=6, max_length=200)


def _get_user(db: Session, user_id: int) -> models.User:
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(404, "Nie znaleziono użytkownika")
    return user


def _admin_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(models.User).where(models.User.is_admin.is_(True)))


@admin_router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(models.User).order_by(func.lower(models.User.username))).all()


@admin_router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserCreateIn, db: Session = Depends(get_db)):
    username = payload.username.strip()
    if not username:
        raise HTTPException(422, "Podaj login")
    taken = db.scalar(select(models.User.id).where(func.lower(models.User.username) == username.lower()))
    if taken is not None:
        raise HTTPException(409, f"Użytkownik „{username}” już istnieje")
    user = models.User(
        username=username, password_hash=hash_password(payload.password), is_admin=payload.is_admin
    )
    db.add(user)
    db.commit()
    return user


@admin_router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    db: Session = Depends(get_db),
    me_: models.User = Depends(current_user),
):
    user = _get_user(db, user_id)
    if user.is_admin and not payload.is_admin:
        if user.id == me_.id:
            raise HTTPException(400, "Nie możesz odebrać uprawnień samemu sobie")
        if _admin_count(db) <= 1:
            raise HTTPException(400, "Musi zostać co najmniej jeden administrator")
    user.is_admin = payload.is_admin
    db.commit()
    return user


@admin_router.post("/{user_id}/password", status_code=204)
def set_user_password(
    user_id: int,
    payload: AdminPasswordIn,
    request: Request,
    db: Session = Depends(get_db),
):
    user = _get_user(db, user_id)
    user.password_hash = hash_password(payload.new_password)
    # Nowe hasło = wylogowanie użytkownika ze wszystkich urządzeń (poza bieżącą sesją admina).
    current = _token_hash(request.cookies.get(COOKIE_NAME, ""))
    db.execute(
        delete(models.UserSession).where(
            models.UserSession.user_id == user.id, models.UserSession.token_hash != current
        )
    )
    db.commit()


@admin_router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int, db: Session = Depends(get_db), me_: models.User = Depends(current_user)
):
    user = _get_user(db, user_id)
    if user.id == me_.id:
        raise HTTPException(400, "Nie możesz usunąć samego siebie")
    # SQLite bez PRAGMA foreign_keys nie kasuje kaskadowo — sprzątamy ręcznie.
    db.execute(delete(models.UserSession).where(models.UserSession.user_id == user.id))
    db.execute(delete(models.ReminderDismissal).where(models.ReminderDismissal.user_id == user.id))
    db.delete(user)
    db.commit()
