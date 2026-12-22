import os
from datetime import date

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database, main

engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestSession = sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def client(monkeypatch):
    database.Base.metadata.drop_all(engine)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(main, "SessionLocal", TestSession)
    today = {"value": date(2026, 12, 1)}
    original_get_today = main.get_today
    monkeypatch.setattr(main, "get_today", lambda: today["value"])

    def get_db():
        with TestSession() as db:
            yield db

    main.app.dependency_overrides[database.get_db] = get_db
    main.app.dependency_overrides[original_get_today] = lambda: today["value"]
    with TestClient(main.app) as c:
        c.today = today
        yield c
    main.app.dependency_overrides.clear()


def test_seed_chores(client):
    names = [c["name"] for c in client.get("/api/chores").json()]
    assert "Czyszczenie zmywarki" in names
    assert len(names) == 6
    assert client.get("/api/alerts").json() == []


def test_shopping_crud(client):
    r = client.post("/api/shopping", json={"name": " Jabłka ", "category": "owoce"})
    assert r.status_code == 201
    item = r.json()
    assert item["name"] == "Jabłka"
    assert client.post("/api/shopping", json={"name": "X", "category": "zle"}).status_code == 422
    client.patch(f"/api/shopping/{item['id']}", json={"bought": True})
    client.delete("/api/shopping/bought")
    assert client.get("/api/shopping").json() == []


def test_alert_and_done_flow(client):
    client.today["value"] = date(2026, 12, 11)
    alerts = client.get("/api/alerts").json()
    titles = {a["title"] for a in alerts}
    assert titles == {"Wykonaj płatność za przedszkole", "Wykonaj płatność za żłobek"}

    chore_id = alerts[0]["chore_id"]
    done = client.post(f"/api/chores/{chore_id}/done").json()
    assert done["done"] and not done["overdue"]
    assert len(client.get("/api/alerts").json()) == 1

    undone = client.post(f"/api/chores/{chore_id}/undo").json()
    assert undone["overdue"]
