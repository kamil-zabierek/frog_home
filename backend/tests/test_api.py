import os
from datetime import date

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database, main
from app.constants import CATEGORY_KEYS
from app.default_products import DEFAULT_PRODUCTS
from app.seed import seed_products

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
        assert c.post("/api/auth/login", json={"username": "Kamil", "password": "Kamil"}).status_code == 200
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


def test_shopping_no_duplicates(client):
    first = client.post("/api/shopping", json={"name": "Jabłka", "category": "owoce"}).json()
    r = client.post("/api/shopping", json={"name": " JABŁKA ", "category": "inne"})
    assert r.status_code == 409
    assert len(client.get("/api/shopping").json()) == 1

    # Kupiony produkt dodany ponownie wraca na listę (ten sam wpis, nowa kategoria).
    client.patch(f"/api/shopping/{first['id']}", json={"bought": True})
    r = client.post("/api/shopping", json={"name": "jabłka", "category": "warzywa"})
    assert r.status_code == 201
    assert r.json()["id"] == first["id"]
    assert not r.json()["bought"] and r.json()["category"] == "warzywa"
    assert len(client.get("/api/shopping").json()) == 1

    # Zmiana nazwy na istniejącą też jest blokowana.
    other = client.post("/api/shopping", json={"name": "Chleb", "category": "pieczywo"}).json()
    r = client.patch(f"/api/shopping/{other['id']}", json={"name": "Jabłka"})
    assert r.status_code == 409


def test_default_products_list():
    assert set(DEFAULT_PRODUCTS) == CATEGORY_KEYS
    assert all(len(names) == 20 for names in DEFAULT_PRODUCTS.values())
    all_names = [n.lower() for names in DEFAULT_PRODUCTS.values() for n in names]
    assert len(all_names) == len(set(all_names)), "nazwy muszą być unikalne"


def test_default_products_seeded_once(client):
    products = client.get("/api/products").json()
    assert len(products) == 300
    banany = next(p for p in products if p["name"] == "Banany")
    assert banany["category"] == "owoce"
    # Zapomniany produkt nie wraca przy kolejnym starcie.
    client.delete(f"/api/products/{banany['id']}")
    with TestSession() as db:
        seed_products(db)
    assert "Banany" not in [p["name"] for p in client.get("/api/products").json()]


def test_known_products(client):
    def find(name):
        return [p for p in client.get("/api/products").json() if p["name"].lower() == name.lower()]

    item = client.post("/api/shopping", json={"name": "Jabłka", "category": "owoce"}).json()
    client.delete(f"/api/shopping/{item['id']}")
    assert [(p["name"], p["category"]) for p in find("jabłka")] == [("Jabłka", "owoce")]

    # Ponowne dodanie (inna wielkość liter) nie tworzy duplikatu, a zmiana kategorii jest zapamiętana.
    item = client.post("/api/shopping", json={"name": "jabłka", "category": "inne"}).json()
    client.patch(f"/api/shopping/{item['id']}", json={"category": "warzywa"})
    client.post("/api/shopping", json={"name": "Pomidorki koktajlowe", "category": "warzywa"})
    products = client.get("/api/products").json()
    # Używane produkty są przed wgranymi domyślnie (najczęściej używane najpierw).
    assert [(p["name"], p["category"]) for p in products[:2]] == [
        ("jabłka", "warzywa"),
        ("Pomidorki koktajlowe", "warzywa"),
    ]

    assert client.delete(f"/api/products/{products[1]['id']}").status_code == 204
    assert find("Pomidorki koktajlowe") == []
    assert client.delete("/api/products/999999").status_code == 404


def test_category_order(client):
    keys = [c["key"] for c in client.get("/api/categories").json()]
    assert keys[0] == "owoce"
    new_order = list(reversed(keys))
    r = client.put("/api/categories/order", json={"keys": new_order})
    assert r.status_code == 200
    assert [c["key"] for c in r.json()] == new_order
    assert [c["key"] for c in client.get("/api/categories").json()] == new_order
    # Brakująca, zdublowana lub nieznana kategoria jest odrzucana.
    assert client.put("/api/categories/order", json={"keys": keys[1:]}).status_code == 422
    assert client.put("/api/categories/order", json={"keys": keys + ["owoce"]}).status_code == 422
    assert client.put("/api/categories/order", json={"keys": keys[1:] + ["zle"]}).status_code == 422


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


def test_calendar_people(client):
    people = client.get("/api/calendar/people").json()
    assert [p["label"] for p in people] == ["Kamil", "Martyna", "Dzieci", "Hesia", "Razem"]
    assert all(p["color"].startswith("#") for p in people)


def test_calendar_events_crud(client):
    r = client.post(
        "/api/events",
        json={"title": " Dentysta ", "person": "kamil", "start_date": "2026-12-23",
              "start_time": "10:00", "end_time": "11:30"},
    )
    assert r.status_code == 201
    ev = r.json()
    assert ev["title"] == "Dentysta" and ev["end_date"] == "2026-12-23"

    # Kilkudniowe, całodniowe.
    client.post(
        "/api/events",
        json={"title": "Ferie", "person": "dzieci", "start_date": "2026-12-28",
              "end_date": "2027-01-03"},
    )
    client.post("/api/events", json={"title": "Kino", "person": "razem", "start_date": "2027-02-01"})

    def titles(start, end):
        return [e["title"] for e in client.get(f"/api/events?start={start}&end={end}").json()]

    assert titles("2026-12-01", "2026-12-31") == ["Dentysta", "Ferie"]
    assert titles("2027-01-01", "2027-01-31") == ["Ferie"]  # zahacza o styczeń
    assert titles("2027-01-04", "2027-01-31") == []

    upd = dict(ev, title="Dentysta – kontrola", start_time=None, end_time=None)
    upd.pop("id")
    r = client.put(f"/api/events/{ev['id']}", json=upd)
    assert r.status_code == 200 and r.json()["start_time"] is None

    assert client.delete(f"/api/events/{ev['id']}").status_code == 204
    assert titles("2026-12-01", "2026-12-31") == ["Ferie"]
    assert client.delete(f"/api/events/{ev['id']}").status_code == 404


def test_calendar_event_validation(client):
    base = {"title": "X", "person": "kamil", "start_date": "2026-12-23"}
    post = lambda **kw: client.post("/api/events", json={**base, **kw}).status_code
    assert post(person="ktos") == 422
    assert post(end_date="2026-12-22") == 422
    assert post(start_time="25:00") == 422
    assert post(start_time="12:00", end_time="11:00") == 422
    assert post(end_time="11:00") == 422
    assert post(start_time="23:00", end_time="01:00", end_date="2026-12-24") == 201


def test_chore_manual_due_date_person_and_calendar(client):
    client.today["value"] = date(2026, 12, 22)
    r = client.post(
        "/api/chores",
        json={"name": "Szczepienie Hesi", "interval": "yearly", "due_date": "2027-10-30",
              "person": "hesia", "in_calendar": True},
    )
    assert r.status_code == 201
    chore = r.json()
    assert chore["due_date"] == "2027-10-30" and chore["due_manual"]
    assert chore["person"] == "hesia" and chore["in_calendar"]

    def cal(start, end):
        return [(e["kind"], e["title"], e["start_date"], e["person"])
                for e in client.get(f"/api/events?start={start}&end={end}").json()]

    assert cal("2027-10-01", "2027-10-31") == [("chore", "Szczepienie Hesi", "2027-10-30", "hesia")]

    # Zmiana terminu przenosi wpis w kalendarzu.
    client.patch(f"/api/chores/{chore['id']}", json={"due_date": "2027-11-05"})
    assert cal("2027-10-01", "2027-10-31") == []
    assert cal("2027-11-01", "2027-11-30") == [("chore", "Szczepienie Hesi", "2027-11-05", "hesia")]

    # Kategorię można wyczyścić; inne pola zostają.
    r = client.patch(f"/api/chores/{chore['id']}", json={"person": None})
    assert r.json()["person"] is None and r.json()["due_date"] == "2027-11-05"

    # Wykonanie kasuje ręczny termin (dalej co roku od wykonania), cofnięcie go przywraca.
    done = client.post(f"/api/chores/{chore['id']}/done").json()
    assert done["due_date"] == "2027-12-22" and not done["due_manual"]
    undone = client.post(f"/api/chores/{chore['id']}/undo").json()
    assert undone["due_date"] == "2027-11-05" and undone["due_manual"]

    # Powrót do terminu z interwału i wyłączenie kalendarza.
    r = client.patch(f"/api/chores/{chore['id']}", json={"due_date": None, "in_calendar": False})
    assert r.json()["due_date"] == "2027-12-22" and not r.json()["due_manual"]
    assert cal("2027-01-01", "2027-12-31") == []


def test_chore_person_validation(client):
    r = client.post("/api/chores", json={"name": "X", "interval": "yearly", "person": "ktos"})
    assert r.status_code == 422


def test_add_missing_columns():
    from sqlalchemy import create_engine as ce, inspect, text

    eng = ce("sqlite://")
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE chores (id INTEGER PRIMARY KEY, name VARCHAR(200), "
                          "interval VARCHAR(40), created_on DATE)"))
        conn.execute(text("INSERT INTO chores VALUES (1, 'A', 'weekly', '2026-12-01')"))
    database.add_missing_columns(eng)
    cols = {c["name"] for c in inspect(eng).get_columns("chores")}
    assert {"due_override", "person", "in_calendar"} <= cols
    with eng.connect() as conn:
        assert conn.execute(text("SELECT in_calendar, person FROM chores")).one() == (0, None)


def test_event_reminders(client):
    client.today["value"] = date(2026, 12, 20)
    ev = client.post(
        "/api/events",
        json={"title": "Wigilia", "person": "razem", "start_date": "2026-12-24",
              "start_time": "17:00", "reminder_days": 3},
    ).json()
    assert ev["reminder_days"] == 3
    client.post("/api/events", json={"title": "Bez przyp.", "person": "kamil", "start_date": "2026-12-21"})

    assert client.get("/api/reminders").json() == []  # 4 dni przed — jeszcze nie
    client.today["value"] = date(2026, 12, 21)
    rem = client.get("/api/reminders").json()
    assert [(r["kind"], r["title"], r["subtitle"], r["color"]) for r in rem] == [
        ("event", "Wigilia", "Za 3 dni, 24.12.2026, 17:00", "#fbc02d")
    ]
    client.today["value"] = date(2026, 12, 23)
    assert client.get("/api/reminders").json()[0]["subtitle"].startswith("Jutro")

    # Zamknięte nie wraca… dopóki nie zmieni się termin.
    assert client.post(f"/api/reminders/event/{ev['id']}/dismiss").status_code == 204
    assert client.get("/api/reminders").json() == []
    upd = {k: ev[k] for k in ("title", "person", "start_time", "end_time", "note", "reminder_days")}
    client.put(f"/api/events/{ev['id']}", json={**upd, "start_date": "2026-12-25"})
    assert [r["title"] for r in client.get("/api/reminders").json()] == ["Wigilia"]

    client.today["value"] = date(2026, 12, 26)  # po wydarzeniu
    assert client.get("/api/reminders").json() == []
    assert client.post("/api/events", json={**upd, "start_date": "2027-01-01", "reminder_days": 2}).status_code == 422


def test_chore_reminders(client):
    client.today["value"] = date(2027, 10, 20)
    chore = client.post(
        "/api/chores",
        json={"name": "Szczepienie Hesi", "interval": "yearly", "due_date": "2027-10-30",
              "person": "hesia", "reminder_days": 7},
    ).json()
    assert chore["reminder_days"] == 7
    assert client.get("/api/reminders").json() == []
    # 2 tygodnie przed: widoczne już 10 dni przed terminem.
    client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": 14})
    assert [r["subtitle"] for r in client.get("/api/reminders").json()] == ["Za 10 dni, 30.10.2027"]
    client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": 7})
    client.today["value"] = date(2027, 10, 23)
    rem = client.get("/api/reminders").json()
    assert [(r["kind"], r["subtitle"], r["color"]) for r in rem] == [("chore", "Za 7 dni, 30.10.2027", "#8d6e63")]

    client.post(f"/api/reminders/chore/{chore['id']}/dismiss")
    assert client.get("/api/reminders").json() == []
    client.patch(f"/api/chores/{chore['id']}", json={"due_date": "2027-10-29"})
    assert len(client.get("/api/reminders").json()) == 1

    # W dniu terminu jest już czerwony alert, nie przypomnienie.
    client.today["value"] = date(2027, 10, 29)
    assert client.get("/api/reminders").json() == []
    assert any(a["chore_id"] == chore["id"] for a in client.get("/api/alerts").json())

    r = client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": None})
    assert r.json()["reminder_days"] is None
    assert client.post("/api/reminders/xyz/1/dismiss").status_code == 404



def test_requires_login(client):
    client.post("/api/auth/logout")
    assert client.get("/api/health").status_code == 200
    for url in ("/api/chores", "/api/shopping", "/api/events?start=2026-12-01&end=2026-12-31",
                "/api/reminders", "/api/auth/me"):
        assert client.get(url).status_code == 401, url
    assert client.post("/api/shopping", json={"name": "X"}).status_code == 401


def test_login_logout_and_users(client):
    assert client.get("/api/auth/me").json()["username"] == "Kamil"
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"username": "Dom", "password": "zle"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "nikt", "password": "nikt"}).status_code == 401
    # Login bez względu na wielkość liter.
    r = client.post("/api/auth/login", json={"username": "martyna", "password": "Martyna"})
    assert r.status_code == 200 and r.json()["username"] == "Martyna"
    assert client.post("/api/auth/login", json={"username": "Dom", "password": "Dom"}).status_code == 200


def test_change_password(client):
    other = TestClient(main.app)  # druga przeglądarka tego samego użytkownika
    other.post("/api/auth/login", json={"username": "Kamil", "password": "Kamil"})
    assert other.get("/api/auth/me").status_code == 200

    bad = client.post("/api/auth/password", json={"current_password": "zle", "new_password": "noweHaslo1"})
    assert bad.status_code == 400
    short = client.post("/api/auth/password", json={"current_password": "Kamil", "new_password": "abc"})
    assert short.status_code == 422
    ok = client.post("/api/auth/password", json={"current_password": "Kamil", "new_password": "noweHaslo1"})
    assert ok.status_code == 204
    assert client.get("/api/auth/me").status_code == 200  # bieżąca sesja zostaje
    assert other.get("/api/auth/me").status_code == 401  # inne urządzenia wylogowane

    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"username": "Kamil", "password": "Kamil"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "Kamil", "password": "noweHaslo1"}).status_code == 200


def test_reminders_per_user_chores_shared(client):
    client.today["value"] = date(2026, 12, 22)
    ev = client.post("/api/events", json={"title": "Wigilia", "person": "razem",
                                          "start_date": "2026-12-24", "reminder_days": 3}).json()
    martyna = TestClient(main.app)
    martyna.post("/api/auth/login", json={"username": "Martyna", "password": "Martyna"})

    # Kamil klika OK — Martyna nadal widzi przypomnienie.
    client.post(f"/api/reminders/event/{ev['id']}/dismiss")
    assert client.get("/api/reminders").json() == []
    assert [r["title"] for r in martyna.get("/api/reminders").json()] == ["Wigilia"]

    # Czynność: „Wykonano” u jednego znika u obojga.
    client.today["value"] = date(2026, 12, 11)
    chore_id = client.get("/api/alerts").json()[0]["chore_id"]
    martyna.post(f"/api/chores/{chore_id}/done")
    assert chore_id not in [a["chore_id"] for a in client.get("/api/alerts").json()]


def test_roles_and_admin_user_management(client):
    me = client.get("/api/auth/me").json()
    assert me["username"] == "Kamil" and me["is_admin"]
    users = client.get("/api/admin/users").json()
    assert [(u["username"], u["is_admin"]) for u in users] == [("Dom", False), ("Kamil", True), ("Martyna", False)]

    # Dodanie, zmiana roli, hasło, usunięcie.
    r = client.post("/api/admin/users", json={"username": " Babcia ", "password": "babcia123"})
    assert r.status_code == 201 and r.json() == {"id": r.json()["id"], "username": "Babcia", "is_admin": False}
    babcia = r.json()["id"]
    assert client.post("/api/admin/users", json={"username": "babcia", "password": "xxxxxx"}).status_code == 409
    assert client.post("/api/admin/users", json={"username": "X", "password": "abc"}).status_code == 422

    b = TestClient(main.app)
    assert b.post("/api/auth/login", json={"username": "Babcia", "password": "babcia123"}).status_code == 200
    assert b.get("/api/admin/users").status_code == 403  # zwykły użytkownik
    assert client.post(f"/api/admin/users/{babcia}/password", json={"new_password": "noweHaslo"}).status_code == 204
    assert b.get("/api/auth/me").status_code == 401  # wylogowana po zmianie hasła przez admina
    assert b.post("/api/auth/login", json={"username": "Babcia", "password": "noweHaslo"}).status_code == 200

    assert client.patch(f"/api/admin/users/{babcia}", json={"is_admin": True}).json()["is_admin"]
    assert b.get("/api/admin/users").status_code == 200
    assert client.delete(f"/api/admin/users/{babcia}").status_code == 204
    assert b.get("/api/auth/me").status_code == 401
    assert client.delete(f"/api/admin/users/{babcia}").status_code == 404

    # Zabezpieczenia: nie usuniesz siebie ani nie odbierzesz sobie roli.
    assert client.delete(f"/api/admin/users/{me['id']}").status_code == 400
    assert client.patch(f"/api/admin/users/{me['id']}", json={"is_admin": False}).status_code == 400


def test_ensure_admin_for_existing_users(client):
    with TestSession() as db:
        from app import models

        for u in db.query(models.User):
            u.is_admin = False
        db.commit()
        main.ensure_admin(db)
        assert [u.username for u in db.query(models.User).filter_by(is_admin=True)] == ["Kamil"]


def _fake_open_meteo(url, params):
    if "geocoding" in url:
        return {"results": [{"name": "Kraków", "latitude": 50.06, "longitude": 19.94,
                             "admin1": "Małopolskie", "country": "Polska"}]}
    hours = [f"2026-12-22T{h:02d}:00" for h in range(24)] + [f"2026-12-23T{h:02d}:00" for h in range(24)] \
        + [f"2026-12-24T{h:02d}:00" for h in range(24)]
    n = len(hours)
    days = [f"2026-12-{d}" for d in range(22, 30)]
    return {
        "current": {"time": "2026-12-22T14:15", "temperature_2m": 2.5, "apparent_temperature": -1.0,
                    "relative_humidity_2m": 80, "wind_speed_10m": 12.0, "precipitation": 0.0,
                    "weather_code": 3, "is_day": 1},
        "hourly": {"time": hours, "temperature_2m": [1.0] * n, "precipitation_probability": [20] * n,
                   "precipitation": [0.1] * n, "weather_code": [61] * n, "is_day": [1] * n},
        "daily": {"time": days, "weather_code": [3] * 8, "temperature_2m_max": [4.0] * 8,
                  "temperature_2m_min": [-2.0] * 8, "precipitation_sum": [1.2] * 8,
                  "precipitation_probability_max": [60] * 8, "sunrise": ["2026-12-22T07:30"] * 8,
                  "sunset": ["2026-12-22T15:40"] * 8},
    }


def test_weather(client, monkeypatch):
    from app import weather

    calls = []
    monkeypatch.setattr(weather, "fetch_json", lambda url, p: calls.append(url) or _fake_open_meteo(url, p))
    weather._cache.clear()

    assert client.get("/api/weather").json() == {"location": None}
    found = client.get("/api/weather/search?q=Krak").json()
    assert found[0]["name"] == "Kraków" and found[0]["region"] == "Małopolskie, Polska"
    assert client.put("/api/weather/location", json=found[0]).status_code == 200

    data = client.get("/api/weather").json()
    assert data["location"]["name"] == "Kraków"
    assert data["current"]["temperature"] == 2.5
    assert data["hourly"][0]["time"] == "2026-12-22T14:00"  # od bieżącej godziny
    assert len(data["hourly"]) == 48 and len(data["daily"]) == 7

    client.get("/api/weather")  # z cache — bez kolejnego zapytania
    assert sum("forecast" in u for u in calls) == 1

    # Lokalizację ustawia tylko administrator.
    m = TestClient(main.app)
    m.post("/api/auth/login", json={"username": "Martyna", "password": "Martyna"})
    assert m.put("/api/weather/location", json=found[0]).status_code == 403
    assert m.get("/api/weather").status_code == 200


def test_weather_upstream_error(client, monkeypatch):
    from app import weather

    def boom(url, params):
        raise OSError("offline")

    weather._cache.clear()
    client.put("/api/weather/location", json={"name": "X", "latitude": 1, "longitude": 2})
    monkeypatch.setattr(weather, "fetch_json", boom)
    r = client.get("/api/weather")
    assert r.status_code == 502 and "Open-Meteo" in r.json()["detail"]


def test_live_requires_login():
    anon = TestClient(main.app)
    assert anon.get("/api/live").status_code == 401


def test_live_publishes_only_successful_changes(client):
    from app.live import broadcaster

    start = broadcaster.version
    client.get("/api/chores")
    assert broadcaster.version == start  # odczyt nie powiadamia

    chore = client.get("/api/chores").json()[0]
    assert client.post(f"/api/chores/{chore['id']}/done").status_code == 200
    assert broadcaster.version == start + 1

    assert client.post("/api/chores/99999/done").status_code == 404
    assert broadcaster.version == start + 1  # nieudana zmiana nie powiadamia

    client.post("/api/auth/login", json={"username": "Kamil", "password": "Kamil"})
    assert broadcaster.version == start + 1  # logowanie nie zmienia danych


def test_live_stream_events():
    import asyncio

    from app import live

    class FakeRequest:
        async def is_disconnected(self):
            return False

    async def run():
        b = live.broadcaster
        queue = b.subscribe()
        stream = live._stream(FakeRequest(), queue)
        assert "event: hello" in await anext(stream)
        b.publish()
        b.publish()  # dwie szybkie zmiany = jedno zdarzenie
        assert await anext(stream) == f"event: change\ndata: {b.version}\n\n"
        b.close_all()
        assert [chunk async for chunk in stream] == []
        assert b.subscribers == 0

    asyncio.run(run())


def test_done_again_before_due_moves_date(client):
    # Łazienka co 2 tygodnie, ale sprzątana częściej: każde „Wykonano” przesuwa termin.
    chore = client.post("/api/chores", json={"name": "Łazienka", "interval": "biweekly"}).json()
    client.today["value"] = date(2026, 12, 21)
    assert client.post(f"/api/chores/{chore['id']}/done").json()["due_date"] == "2027-01-04"
    client.today["value"] = date(2026, 12, 22)
    out = client.post(f"/api/chores/{chore['id']}/done").json()
    assert out["last_done"] == "2026-12-22" and out["due_date"] == "2027-01-05"
    # Drugie kliknięcie tego samego dnia nic nie dubluje, a cofnięcie wraca do wczoraj.
    client.post(f"/api/chores/{chore['id']}/done")
    assert client.post(f"/api/chores/{chore['id']}/undo").json()["last_done"] == "2026-12-21"
