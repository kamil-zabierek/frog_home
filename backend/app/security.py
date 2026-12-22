"""Hasła (PBKDF2), sesje w ciasteczku HttpOnly i zależności sprawdzające logowanie."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import models
from .config import settings
from .database import get_db
from .text import normalize_key

COOKIE_NAME = "frog_session"
SESSION_TTL = timedelta(days=90)  # wylogowanie po 90 dniach nieużywania
SESSION_REFRESH = timedelta(hours=1)
PBKDF2_ITERATIONS = 240_000
# Ścieżki API dostępne bez logowania.
PUBLIC_PATHS = frozenset({"/api/health", "/api/auth/login"})
# Ścieżki, które same sprawdzają logowanie (np. długie strumienie SSE: nie trzymamy
# sesji bazy przez cały czas trwania połączenia).
SELF_AUTH_PATHS = frozenset({"/api/live"})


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


# ---------- Sesje ----------


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _utcnow() -> datetime:
    # Czas UTC bez strefy (SQLite przechowuje daty bez strefy).
    return datetime.now(UTC).replace(tzinfo=None)


def find_user(db: Session, username: str) -> models.User | None:
    return db.scalar(select(models.User).where(models.User.username_key == normalize_key(username)))


def start_session(db: Session, response: Response, user: models.User) -> None:
    token = secrets.token_urlsafe(32)
    db.add(models.UserSession(token_hash=_token_hash(token), user_id=user.id, last_seen=_utcnow()))
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def end_session(db: Session, request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(models.UserSession).where(models.UserSession.token_hash == _token_hash(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")


def end_other_sessions(db: Session, request: Request, user: models.User) -> None:
    """Wylogowuje użytkownika ze wszystkich urządzeń poza bieżącą sesją (bez commitu)."""
    current = _token_hash(request.cookies.get(COOKIE_NAME, ""))
    db.execute(
        delete(models.UserSession).where(
            models.UserSession.user_id == user.id, models.UserSession.token_hash != current
        )
    )


# ---------- Zależności ----------


def current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    token = request.cookies.get(COOKIE_NAME)
    session = db.get(models.UserSession, _token_hash(token)) if token else None
    if session is None or _utcnow() - session.last_seen > SESSION_TTL:
        raise HTTPException(401, "Zaloguj się")
    # „Ostatnio widziano” odświeżamy najwyżej raz na godzinę, żeby nie pisać do bazy przy każdym żądaniu.
    if _utcnow() - session.last_seen > SESSION_REFRESH:
        session.last_seen = _utcnow()
        db.commit()
    return session.user


def require_login(request: Request, db: Session = Depends(get_db)) -> None:
    """Zależność całej aplikacji: każde /api/… poza PUBLIC_PATHS wymaga zalogowania."""
    if request.url.path in PUBLIC_PATHS or request.url.path in SELF_AUTH_PATHS:
        return
    current_user(request, db)


def require_admin(user: models.User = Depends(current_user)) -> models.User:
    if not user.is_admin:
        raise HTTPException(403, "Tylko dla administratora")
    return user
