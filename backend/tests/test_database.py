"""Schemat bazy: migracje zgodne z modelami, klucze obce i unikalność nazw."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app import models
from app.database import Base, SessionLocal, engine


def test_migrations_match_models(client):
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"render_as_batch": True})
        assert compare_metadata(context, Base.metadata) == [], "brakuje migracji: alembic revision --autogenerate"


def count(model) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model))


def test_deleting_items_removes_their_dismissed_reminders(client, login_as):
    client.today.value = client.today.value.replace(day=20)
    ev = client.post(
        "/api/events", json={"title": "Wigilia", "person": "razem", "start_date": "2026-12-24", "reminder_days": 7}
    ).json()
    chore = client.post(
        "/api/chores", json={"name": "Choinka", "interval": "yearly", "due_date": "2026-12-23", "reminder_days": 7}
    ).json()
    other = login_as("Martyna")
    for c in (client, other):
        assert c.post(f"/api/reminders/event/{ev['id']}/dismiss").status_code == 204
        assert c.post(f"/api/reminders/chore/{chore['id']}/dismiss").status_code == 204
    assert count(models.ReminderDismissal) == 4

    client.delete(f"/api/events/{ev['id']}")
    assert count(models.ReminderDismissal) == 2
    client.post(f"/api/chores/{chore['id']}/done")  # wpis w historii wykonań
    client.delete(f"/api/chores/{chore['id']}")
    assert count(models.ReminderDismissal) == 0
    assert count(models.ChoreLog) == 0


def test_deleting_user_removes_sessions_and_dismissals(client, login_as):
    client.today.value = client.today.value.replace(day=20)
    ev = client.post(
        "/api/events", json={"title": "Wigilia", "person": "razem", "start_date": "2026-12-24", "reminder_days": 7}
    ).json()
    other = login_as("Babcia")
    other.post(f"/api/reminders/event/{ev['id']}/dismiss")
    babcia = next(u for u in client.get("/api/admin/users").json() if u["username"] == "Babcia")
    assert count(models.UserSession) == 2

    assert client.delete(f"/api/admin/users/{babcia['id']}").status_code == 204
    assert count(models.UserSession) == 1
    assert count(models.ReminderDismissal) == 0


def test_recipe_category_in_use_is_protected_by_database(client):
    with SessionLocal() as db:
        category = db.scalar(select(models.RecipeCategory).where(models.RecipeCategory.key == "ciasta"))
        db.delete(category)
        with pytest.raises(IntegrityError):
            db.commit()


def test_usernames_unique_regardless_of_polish_letter_case(client, login_as):
    login_as("Łukasz")
    r = client.post("/api/admin/users", json={"username": "łUKASZ", "password": "haslo123"})
    assert r.status_code == 409
    assert client.post("/api/auth/logout").status_code == 204
    assert client.post("/api/auth/login", json={"username": "ŁUKASZ", "password": "haslo123"}).status_code == 200


def test_shopping_names_unique_in_database(client):
    client.post("/api/shopping", json={"name": "Żurek"})
    with SessionLocal() as db:
        db.add(models.ShoppingItem(name=" żUREK "))
        with pytest.raises(IntegrityError):
            db.commit()


def test_backup_is_a_consistent_copy(client, tmp_path):
    import sqlite3

    from app.backup import backup_bytes
    from tests.conftest import DB_FILE

    client.post("/api/shopping", json={"name": "Kopia"})
    copy = tmp_path / "copy.db"
    copy.write_bytes(backup_bytes(str(DB_FILE)))
    with sqlite3.connect(copy) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("SELECT name FROM shopping_items").fetchall() == [("Kopia",)]
