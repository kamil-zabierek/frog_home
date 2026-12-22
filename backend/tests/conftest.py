import os
import tempfile
from datetime import date, datetime
from pathlib import Path

# Baza testowa w pliku tymczasowym — ustawiona przed importem aplikacji (engine powstaje przy imporcie).
DB_FILE = Path(tempfile.mkdtemp(prefix="frog-test-")) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{DB_FILE}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402
from app.clock import get_now, get_today  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

# Czynności nie mają danych startowych — testy zakładają sobie stały zestaw.
TEST_CHORES = [
    {"name": "Sprzątanie łazienki", "interval": "biweekly"},
    {"name": "Czyszczenie wentylacji", "interval": "bimonthly"},
    {"name": "Czyszczenie suszarki", "interval": "quarterly"},
    {"name": "Czyszczenie zmywarki", "interval": "quarterly"},
    {"name": "Płatność za przedszkole", "interval": "by_day_5"},
    {"name": "Płatność za żłobek", "interval": "by_day_5"},
]


class Clock:
    """Sterowany „dzisiaj” i „teraz” (dependency_overrides)."""

    def __init__(self) -> None:
        self.value = date(2026, 12, 1)
        self.now: datetime | None = None

    def get_now(self) -> datetime:
        return self.now or datetime.combine(self.value, datetime.min.time(), settings.timezone).replace(hour=12)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def client(clock):
    # Świeża baza dla każdego testu: przy starcie aplikacja uruchamia migracje i dane startowe.
    engine.dispose()
    DB_FILE.unlink(missing_ok=True)
    app.dependency_overrides[get_today] = lambda: clock.value
    app.dependency_overrides[get_now] = clock.get_now
    with TestClient(app) as c:
        c.today = clock
        with SessionLocal() as db:
            db.add_all(models.Chore(created_on=clock.value, **ch) for ch in TEST_CHORES)
            db.commit()
        assert c.post("/api/auth/login", json={"username": "admin", "password": "admin"}).status_code == 200
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def login_as(client):
    def login(username: str, password: str = "haslo123") -> TestClient:
        """Zakłada konto (jako zalogowany admin) i zwraca nowego klienta zalogowanego na nie."""
        r = client.post("/api/admin/users", json={"username": username, "password": password})
        assert r.status_code == 201
        other = TestClient(app)
        assert other.post("/api/auth/login", json={"username": username, "password": password}).status_code == 200
        return other

    return login
