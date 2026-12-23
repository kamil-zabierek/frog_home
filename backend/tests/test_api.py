from datetime import date, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select

from app import models
from app.constants import load_json
from app.database import SessionLocal
from app.main import app
from app.seed import seed

PRODUCTS = load_json("products.json")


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


def test_products_seeded_from_json(client):
    products = client.get("/api/products").json()
    assert len(products) == sum(map(len, PRODUCTS.values()))
    banany = next(p for p in products if p["name"] == "Banany")
    assert banany["category"] == "owoce"
    # Zapomniany produkt nie wraca przy kolejnym starcie (tabela nie jest pusta).
    client.delete(f"/api/products/{banany['id']}")
    with SessionLocal() as db:
        seed(db)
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
    assert client.put("/api/categories/order", json={"keys": [*keys, "owoce"]}).status_code == 422
    assert client.put("/api/categories/order", json={"keys": [*keys[1:], "zle"]}).status_code == 422


def test_alert_and_done_flow(client):
    client.today.value = date(2026, 12, 11)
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
    assert [p["label"] for p in people] == ["Kamil", "Martyna", "Dzieci", "Hesia", "Auto", "Razem"]
    assert all(p["color"].startswith("#") for p in people)


def test_calendar_events_crud(client):
    r = client.post(
        "/api/events",
        json={
            "title": " Dentysta ",
            "person": "kamil",
            "start_date": "2026-12-23",
            "start_time": "10:00",
            "end_time": "11:30",
        },
    )
    assert r.status_code == 201
    ev = r.json()
    assert ev["title"] == "Dentysta" and ev["end_date"] == "2026-12-23"

    # Kilkudniowe, całodniowe.
    client.post(
        "/api/events",
        json={"title": "Ferie", "person": "dzieci", "start_date": "2026-12-28", "end_date": "2027-01-03"},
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

    def post(**kw):
        return client.post("/api/events", json={**base, **kw}).status_code

    assert post(person="ktos") == 422
    assert post(end_date="2026-12-22") == 422
    assert post(start_time="25:00") == 422
    assert post(start_time="12:00", end_time="11:00") == 422
    assert post(end_time="11:00") == 422
    assert post(start_time="23:00", end_time="01:00", end_date="2026-12-24") == 201


def test_chore_manual_due_date_person_and_calendar(client):
    client.today.value = date(2026, 12, 22)
    r = client.post(
        "/api/chores",
        json={
            "name": "Szczepienie Hesi",
            "interval": "yearly",
            "due_date": "2027-10-30",
            "person": "hesia",
            "in_calendar": True,
        },
    )
    assert r.status_code == 201
    chore = r.json()
    assert chore["due_date"] == "2027-10-30" and chore["due_manual"]
    assert chore["person"] == "hesia" and chore["in_calendar"]

    def cal(start, end):
        return [
            (e["kind"], e["title"], e["start_date"], e["person"])
            for e in client.get(f"/api/events?start={start}&end={end}").json()
        ]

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


def test_event_reminders(client):
    client.today.value = date(2026, 12, 20)
    ev = client.post(
        "/api/events",
        json={
            "title": "Wigilia",
            "person": "razem",
            "start_date": "2026-12-24",
            "start_time": "17:00",
            "reminder_days": 3,
        },
    ).json()
    assert ev["reminder_days"] == 3
    client.post("/api/events", json={"title": "Bez przyp.", "person": "kamil", "start_date": "2026-12-21"})

    assert client.get("/api/reminders").json() == []  # 4 dni przed — jeszcze nie
    client.today.value = date(2026, 12, 21)
    rem = client.get("/api/reminders").json()
    assert [(r["kind"], r["title"], r["subtitle"], r["color"]) for r in rem] == [
        ("event", "Wigilia", "Za 3 dni, 24.12.2026, 17:00", "#fbc02d")
    ]
    client.today.value = date(2026, 12, 23)
    assert client.get("/api/reminders").json()[0]["subtitle"].startswith("Jutro")

    # Zamknięte nie wraca… dopóki nie zmieni się termin.
    assert client.post(f"/api/reminders/event/{ev['id']}/dismiss").status_code == 204
    assert client.get("/api/reminders").json() == []
    upd = {k: ev[k] for k in ("title", "person", "start_time", "end_time", "note", "reminder_days")}
    client.put(f"/api/events/{ev['id']}", json={**upd, "start_date": "2026-12-25"})
    assert [r["title"] for r in client.get("/api/reminders").json()] == ["Wigilia"]

    client.today.value = date(2026, 12, 26)  # po wydarzeniu
    assert client.get("/api/reminders").json() == []
    assert client.post("/api/events", json={**upd, "start_date": "2027-01-01", "reminder_days": 2}).status_code == 422


def test_chore_reminders(client):
    client.today.value = date(2027, 10, 20)
    chore = client.post(
        "/api/chores",
        json={
            "name": "Szczepienie Hesi",
            "interval": "yearly",
            "due_date": "2027-10-30",
            "person": "hesia",
            "reminder_days": 7,
        },
    ).json()
    assert chore["reminder_days"] == 7
    assert client.get("/api/reminders").json() == []
    # 2 tygodnie przed: widoczne już 10 dni przed terminem.
    client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": 14})
    assert [r["subtitle"] for r in client.get("/api/reminders").json()] == ["Za 10 dni, 30.10.2027"]
    client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": 7})
    client.today.value = date(2027, 10, 23)
    rem = client.get("/api/reminders").json()
    assert [(r["kind"], r["subtitle"], r["color"]) for r in rem] == [("chore", "Za 7 dni, 30.10.2027", "#8d6e63")]

    client.post(f"/api/reminders/chore/{chore['id']}/dismiss")
    assert client.get("/api/reminders").json() == []
    client.patch(f"/api/chores/{chore['id']}", json={"due_date": "2027-10-29"})
    assert len(client.get("/api/reminders").json()) == 1

    # W dniu terminu jest już czerwony alert, nie przypomnienie.
    client.today.value = date(2027, 10, 29)
    assert client.get("/api/reminders").json() == []
    assert any(a["chore_id"] == chore["id"] for a in client.get("/api/alerts").json())

    r = client.patch(f"/api/chores/{chore['id']}", json={"reminder_days": None})
    assert r.json()["reminder_days"] is None
    assert client.post("/api/reminders/xyz/1/dismiss").status_code == 422


def test_requires_login(client):
    client.post("/api/auth/logout")
    assert client.get("/api/health").status_code == 200
    for url in (
        "/api/chores",
        "/api/shopping",
        "/api/events?start=2026-12-01&end=2026-12-31",
        "/api/reminders",
        "/api/auth/me",
    ):
        assert client.get(url).status_code == 401, url
    assert client.post("/api/shopping", json={"name": "X"}).status_code == 401


def test_roles_and_admin_user_management(client):
    me = client.get("/api/auth/me").json()
    assert me["username"] == "admin" and me["is_admin"]
    users = client.get("/api/admin/users").json()
    assert [(u["username"], u["is_admin"]) for u in users] == [("admin", True)]

    # Dodanie, zmiana roli, hasło, usunięcie.
    r = client.post("/api/admin/users", json={"username": " Babcia ", "password": "babcia123"})
    assert r.status_code == 201 and r.json() == {"id": r.json()["id"], "username": "Babcia", "is_admin": False}
    babcia = r.json()["id"]
    assert client.post("/api/admin/users", json={"username": "babcia", "password": "xxxxxx"}).status_code == 409
    assert client.post("/api/admin/users", json={"username": "X", "password": "abc"}).status_code == 422

    b = TestClient(app)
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


def test_login_logout(client):
    assert client.get("/api/auth/me").json() == {"id": 1, "username": "admin", "is_admin": True}
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"username": "admin", "password": "zle"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "nikt", "password": "admin"}).status_code == 401
    # Login bez względu na wielkość liter.
    assert client.post("/api/auth/login", json={"username": " ADMIN ", "password": "admin"}).status_code == 200


def test_single_default_admin(client):
    with SessionLocal() as db:
        assert [(u.username, u.is_admin) for u in db.scalars(select(models.User))] == [("admin", True)]


def test_rename(client, login_as):
    r = client.patch("/api/auth/me", json={"username": " Kamil "})
    assert r.status_code == 200 and r.json()["username"] == "Kamil"
    assert client.patch("/api/auth/me", json={"username": "  "}).status_code == 422
    login_as("Martyna")
    assert client.patch("/api/auth/me", json={"username": "martyna"}).status_code == 409
    # Własna nazwa w innej wielkości liter jest w porządku.
    assert client.patch("/api/auth/me", json={"username": "KAMIL"}).status_code == 200
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "kamil", "password": "admin"}).status_code == 200


def test_change_password(client):
    other = TestClient(app)  # druga przeglądarka tego samego użytkownika
    other.post("/api/auth/login", json={"username": "admin", "password": "admin"})
    assert other.get("/api/auth/me").status_code == 200

    bad = client.post("/api/auth/password", json={"current_password": "zle", "new_password": "noweHaslo1"})
    assert bad.status_code == 400
    short = client.post("/api/auth/password", json={"current_password": "admin", "new_password": "abc"})
    assert short.status_code == 422
    ok = client.post("/api/auth/password", json={"current_password": "admin", "new_password": "noweHaslo1"})
    assert ok.status_code == 204
    assert client.get("/api/auth/me").status_code == 200  # bieżąca sesja zostaje
    assert other.get("/api/auth/me").status_code == 401  # inne urządzenia wylogowane

    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"username": "admin", "password": "admin"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "admin", "password": "noweHaslo1"}).status_code == 200


def test_reminders_per_user_chores_shared(client, login_as):
    client.today.value = date(2026, 12, 22)
    ev = client.post(
        "/api/events", json={"title": "Wigilia", "person": "razem", "start_date": "2026-12-24", "reminder_days": 3}
    ).json()
    martyna = login_as("Martyna")

    # Admin klika OK — Martyna nadal widzi przypomnienie.
    client.post(f"/api/reminders/event/{ev['id']}/dismiss")
    assert client.get("/api/reminders").json() == []
    assert [r["title"] for r in martyna.get("/api/reminders").json()] == ["Wigilia"]

    # Czynność: „Wykonano” u jednego znika u obojga.
    client.today.value = date(2026, 12, 11)
    chore_id = client.get("/api/alerts").json()[0]["chore_id"]
    martyna.post(f"/api/chores/{chore_id}/done")
    assert chore_id not in [a["chore_id"] for a in client.get("/api/alerts").json()]


def _fake_open_meteo(url, params):
    if "geocoding" in url:
        return {
            "results": [
                {"name": "Kraków", "latitude": 50.06, "longitude": 19.94, "admin1": "Małopolskie", "country": "Polska"}
            ]
        }
    hours = (
        [f"2026-12-22T{h:02d}:00" for h in range(24)]
        + [f"2026-12-23T{h:02d}:00" for h in range(24)]
        + [f"2026-12-24T{h:02d}:00" for h in range(24)]
    )
    n = len(hours)
    days = [f"2026-12-{d}" for d in range(22, 30)]
    return {
        "current": {
            "time": "2026-12-22T14:15",
            "temperature_2m": 2.5,
            "apparent_temperature": -1.0,
            "relative_humidity_2m": 80,
            "wind_speed_10m": 12.0,
            "precipitation": 0.0,
            "weather_code": 3,
            "is_day": 1,
        },
        "hourly": {
            "time": hours,
            "temperature_2m": [1.0] * n,
            "precipitation_probability": [20] * n,
            "precipitation": [0.1] * n,
            "weather_code": [61] * n,
            "is_day": [1] * n,
        },
        "daily": {
            "time": days,
            "weather_code": [3] * 8,
            "temperature_2m_max": [4.0] * 8,
            "temperature_2m_min": [-2.0] * 8,
            "precipitation_sum": [1.2] * 8,
            "precipitation_probability_max": [60] * 8,
            "sunrise": ["2026-12-22T07:30"] * 8,
            "sunset": ["2026-12-22T15:40"] * 8,
        },
    }


def test_weather(client, monkeypatch, login_as):
    from app.services import weather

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
    m = login_as("Martyna")
    assert m.put("/api/weather/location", json=found[0]).status_code == 403
    assert m.get("/api/weather").status_code == 200


def test_weather_upstream_error(client, monkeypatch):
    from app.services import weather

    def boom(url, params):
        raise OSError("offline")

    weather._cache.clear()
    client.put("/api/weather/location", json={"name": "X", "latitude": 1, "longitude": 2})
    monkeypatch.setattr(weather, "fetch_json", boom)
    r = client.get("/api/weather")
    assert r.status_code == 502 and "Open-Meteo" in r.json()["detail"]


def test_live_requires_login():
    anon = TestClient(app)
    assert anon.get("/api/live").status_code == 401


def test_live_publishes_only_successful_changes(client):
    from app.live import broadcaster

    start = broadcaster.version
    client.get("/api/chores")
    assert broadcaster.version == start  # odczyt nie powiadamia

    chore = client.get("/api/chores").json()[0]
    r = client.post(f"/api/chores/{chore['id']}/done")
    assert r.status_code == 200
    assert broadcaster.version == start + 1
    assert r.headers["X-Live-Version"] == str(start + 1)  # karta rozpozna własną zmianę

    assert client.post("/api/chores/99999/done").status_code == 404
    assert broadcaster.version == start + 1  # nieudana zmiana nie powiadamia

    client.post("/api/auth/login", json={"username": "admin", "password": "admin"})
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
        stream = live.event_stream(FakeRequest(), queue)
        assert "event: hello" in await anext(stream)
        b.publish()
        b.publish()  # dwie szybkie zmiany = jedno zdarzenie
        assert await anext(stream) == f"event: change\ndata: {b.version}\n\n"
        b.close_all()
        assert [chunk async for chunk in stream] == []
        assert b.subscribers == 0

    asyncio.run(run())


def test_live_streams_closed_at_server_shutdown():
    import asyncio

    from uvicorn.server import Server

    from app import live

    async def run():
        queue = live.broadcaster.subscribe()
        assert Server.shutdown.closes_live_streams
        live.close_streams_on_shutdown()  # ponowne wywołanie nie owija drugi raz
        assert not hasattr(Server.shutdown.__wrapped__, "closes_live_streams")
        live.broadcaster.close_all()
        assert queue.get_nowait() is None
        live.broadcaster.unsubscribe(queue)

    asyncio.run(run())


def test_done_again_before_due_moves_date(client):
    # Łazienka co 2 tygodnie, ale sprzątana częściej: każde „Wykonano” przesuwa termin.
    chore = client.post("/api/chores", json={"name": "Łazienka", "interval": "biweekly"}).json()
    client.today.value = date(2026, 12, 21)
    assert client.post(f"/api/chores/{chore['id']}/done").json()["due_date"] == "2027-01-04"
    client.today.value = date(2026, 12, 22)
    out = client.post(f"/api/chores/{chore['id']}/done").json()
    assert out["last_done"] == "2026-12-22" and out["due_date"] == "2027-01-05"
    # Drugie kliknięcie tego samego dnia nic nie dubluje, a cofnięcie wraca do wczoraj.
    client.post(f"/api/chores/{chore['id']}/done")
    assert client.post(f"/api/chores/{chore['id']}/undo").json()["last_done"] == "2026-12-21"


def test_notifications_schedule(client):
    from app.config import settings

    client.today.value = date(2026, 12, 1)
    client.today.now = datetime(2026, 12, 1, 12, 0, tzinfo=settings.timezone)
    for c in client.get("/api/chores").json():
        client.delete(f"/api/chores/{c['id']}")

    chore = client.post(
        "/api/chores",
        json={"name": "Szczepienie", "interval": "yearly", "due_date": "2026-12-20", "reminder_days": 7},
    ).json()
    client.post(
        "/api/events",
        json={
            "title": "Dentysta",
            "person": "kamil",
            "start_date": "2026-12-10",
            "start_time": "15:30",
            "reminder_days": 3,
        },
    )
    plan = client.get("/api/notifications").json()
    assert [(n["title"], n["at"][:16]) for n in plan] == [
        ("🔔 Dentysta", "2026-12-07T09:00"),
        ("🔔 Szczepienie", "2026-12-13T09:00"),
        ("Wykonaj szczepienie", "2026-12-20T09:00"),
    ]
    assert plan[0]["body"] == "Za 3 dni, 10.12.2026, 15:30"
    assert plan[2]["body"] == "Termin: dziś"

    # Po terminie: najbliższa 9:00 (dziś już minęła → jutro), przypomnienie znika.
    client.today.now = datetime(2026, 12, 21, 10, 0, tzinfo=settings.timezone)
    client.today.value = date(2026, 12, 21)
    plan = client.get("/api/notifications").json()
    assert [(n["title"], n["at"][:16]) for n in plan] == [("Wykonaj szczepienie", "2026-12-22T09:00")]

    # Wykonane → nic do powiadomienia w tym okresie (następny termin za rok, poza horyzontem).
    client.post(f"/api/chores/{chore['id']}/done")
    assert client.get("/api/notifications").json() == []


def test_admin_product_base(client, login_as):
    products = client.get("/api/admin/products").json()
    assert len(products) == sum(map(len, PRODUCTS.values()))
    keys = [p["name"].lower() for p in products]
    assert keys == sorted(keys) and "uses" in products[0]

    r = client.post("/api/admin/products", json={"name": " Kiełbasa śląska ", "category": "mieso"})
    assert r.status_code == 201 and r.json()["name"] == "Kiełbasa śląska" and r.json()["uses"] == 0
    pid = r.json()["id"]
    assert client.post("/api/admin/products", json={"name": "KIEŁBASA ŚLĄSKA"}).status_code == 409
    assert client.post("/api/admin/products", json={"name": "X", "category": "zle"}).status_code == 422

    r = client.patch(f"/api/admin/products/{pid}", json={"name": "Kiełbasa krakowska", "category": "inne"})
    assert r.json()["name"] == "Kiełbasa krakowska" and r.json()["category"] == "inne"
    banany = next(p for p in products if p["name"] == "Banany")
    assert client.patch(f"/api/admin/products/{pid}", json={"name": "banany"}).status_code == 409
    # Ta sama nazwa (inna wielkość liter) dla tego samego produktu jest w porządku.
    assert client.patch(f"/api/admin/products/{pid}", json={"name": "kiełbasa Krakowska"}).status_code == 200
    assert "kiełbasa Krakowska" in [p["name"] for p in client.get("/api/products").json()]

    assert client.delete(f"/api/admin/products/{banany['id']}").status_code == 204
    assert client.delete(f"/api/admin/products/{banany['id']}").status_code == 404
    assert client.patch("/api/admin/products/999999", json={"name": "Y"}).status_code == 404

    # Zwykły użytkownik nie ma dostępu.
    b = login_as("Babcia")
    assert b.get("/api/admin/products").status_code == 403
    assert b.post("/api/admin/products", json={"name": "Z"}).status_code == 403


def test_recipes(client):
    import base64

    cats = [c["key"] for c in client.get("/api/recipe-categories").json()]
    assert cats == ["zupy", "ciasta", "zapiekanki", "salatki"]
    seeded = {r["title"]: r for r in client.get("/api/recipes").json()}
    assert set(seeded) == {"Ciasto na pizzę (cienkie)", "Naleśniki", "Sałatka jarzynowa"}
    assert seeded["Sałatka jarzynowa"]["category"] == "salatki"
    assert seeded["Naleśniki"]["category"] == "ciasta" and len(seeded["Naleśniki"]["steps"]) == 5
    assert not seeded["Naleśniki"]["has_image"]
    assert seeded["Ciasto na pizzę (cienkie)"]["category"] == "ciasta"

    with SessionLocal() as db:
        seed(db)
    assert len(client.get("/api/recipes").json()) == 3  # ponowny start niczego nie dubluje

    png = "data:image/png;base64," + base64.b64encode(b"\x89PNG fake").decode()
    r = client.post(
        "/api/recipes",
        json={
            "title": " Żurek ",
            "category": "zupy",
            "servings": " ",
            "ingredients": ["1 l zakwasu", "  ", "kiełbasa"],
            "steps": ["Gotuj", ""],
            "image": png,
        },
    )
    assert r.status_code == 201
    rec = r.json()
    assert rec["title"] == "Żurek" and rec["servings"] is None
    assert rec["ingredients"] == ["1 l zakwasu", "kiełbasa"] and rec["steps"] == ["Gotuj"]
    assert rec["has_image"] and rec["image_version"] == 1
    img = client.get(f"/api/recipes/{rec['id']}/image")
    assert img.status_code == 200 and img.content == b"\x89PNG fake" and img.headers["content-type"] == "image/png"

    body = {"title": "Żurek", "category": "zupy", "ingredients": [], "steps": []}
    r = client.put(f"/api/recipes/{rec['id']}", json=body)  # bez "image" — zdjęcie zostaje
    assert r.json()["has_image"] and r.json()["image_version"] == 1
    r = client.put(f"/api/recipes/{rec['id']}", json={**body, "image": ""})
    assert not r.json()["has_image"]
    assert client.get(f"/api/recipes/{rec['id']}/image").status_code == 404

    assert client.post("/api/recipes", json={**body, "category": "x"}).status_code == 422
    assert client.post("/api/recipes", json={**body, "image": "data:text/html;base64,PGI+"}).status_code == 422
    assert client.delete(f"/api/recipes/{rec['id']}").status_code == 204
    assert client.delete(f"/api/recipes/{rec['id']}").status_code == 404


def test_one_time_chores(client):
    from datetime import timedelta

    assert client.get("/api/intervals").json()[0] == {"key": "once", "label": "jednorazowa"}
    today = client.today.value

    # Bez terminu: brak alertu, przypomnienia, powiadomienia i wpisu w kalendarzu.
    r = client.post(
        "/api/chores", json={"name": "Wymienić żarówkę", "interval": "once", "in_calendar": True, "reminder_days": 3}
    )
    assert r.status_code == 201
    loose = r.json()
    assert loose["interval_label"] == "jednorazowa" and loose["due_date"] is None and not loose["overdue"]
    span = {"start": str(today - timedelta(days=40)), "end": str(today + timedelta(days=400))}
    assert "Wymienić żarówkę" not in [e["title"] for e in client.get("/api/events", params=span).json()]
    assert client.get("/api/alerts").json() == []
    assert client.get("/api/reminders").json() == []
    assert not [n for n in client.get("/api/notifications").json() if "żarówk" in n["title"]]
    assert client.post(f"/api/reminders/chore/{loose['id']}/dismiss").status_code == 404

    # Z terminem: działa jak termin ręczny (przypomnienie, potem czerwony alert).
    due = today + timedelta(days=2)
    dated = client.post(
        "/api/chores", json={"name": "Odebrać paczkę", "interval": "once", "due_date": str(due), "reminder_days": 3}
    ).json()
    assert dated["due_date"] == str(due)
    assert [r["title"] for r in client.get("/api/reminders").json()] == ["Odebrać paczkę"]
    client.today.value = due
    assert [a["title"] for a in client.get("/api/alerts").json()] == ["Wykonaj odebrać paczkę"]

    # Wykonanie usuwa czynność jednorazową; cykliczne zostają.
    r = client.post(f"/api/chores/{dated['id']}/done")
    assert r.status_code == 200 and r.json()["done"]
    client.post(f"/api/chores/{loose['id']}/done")
    names = [c["name"] for c in client.get("/api/chores").json()]
    assert "Odebrać paczkę" not in names and "Wymienić żarówkę" not in names
    assert len(names) == 6
    assert dated["id"] not in [a["chore_id"] for a in client.get("/api/alerts").json()]
    assert client.post(f"/api/chores/{dated['id']}/done").status_code == 404

    # Zmiana cyklicznej na jednorazową bez terminu.
    first = client.get("/api/chores").json()[0]
    r = client.patch(f"/api/chores/{first['id']}", json={"interval": "once", "due_date": None})
    assert r.json()["due_date"] is None and r.json()["interval"] == "once"


def test_recipe_categories_crud(client):
    cats = client.get("/api/recipe-categories").json()
    assert cats[0] == {"key": "zupy", "label": "Zupy", "emoji": "🍲", "recipes": 0}
    assert {c["key"]: c["recipes"] for c in cats}["ciasta"] == 2

    r = client.post("/api/recipe-categories", json={"label": " Sałatki i dania z łososia ", "emoji": "🥗"})
    assert r.status_code == 201
    assert r.json() == {
        "key": "salatki_i_dania_z_lososia",
        "label": "Sałatki i dania z łososia",
        "emoji": "🥗",
        "recipes": 0,
    }
    key = r.json()["key"]
    duplicate = {"label": "SAŁATKI I DANIA Z ŁOSOSIA", "emoji": "x"}
    assert client.post("/api/recipe-categories", json=duplicate).status_code == 409
    assert client.post("/api/recipe-categories", json={"label": "  ", "emoji": "x"}).status_code == 422
    assert client.post("/api/recipe-categories", json={"label": "X"}).status_code == 422  # emoji wymagane
    assert [c["key"] for c in client.get("/api/recipe-categories").json()][-1] == key  # na końcu listy

    # Przepis w nowej kategorii; nieznana kategoria odrzucona.
    recipe = {"title": "Sałatka", "category": key, "ingredients": [], "steps": []}
    rid = client.post("/api/recipes", json=recipe).json()["id"]
    assert client.post("/api/recipes", json={**recipe, "category": "nie_ma"}).status_code == 422

    # Edycja nazwy i emoji nie zmienia klucza zapisanego w przepisach.
    r = client.patch(f"/api/recipe-categories/{key}", json={"label": "Sałatki z łososiem", "emoji": "🥬"})
    assert r.json() == {"key": key, "label": "Sałatki z łososiem", "emoji": "🥬", "recipes": 1}
    assert client.patch(f"/api/recipe-categories/{key}", json={"label": "zupy"}).status_code == 409
    assert client.patch("/api/recipe-categories/nie_ma", json={"label": "Y"}).status_code == 404

    # Kategorii z przepisami nie da się usunąć; pustą — tak.
    assert client.delete(f"/api/recipe-categories/{key}").status_code == 409
    client.delete(f"/api/recipes/{rid}")
    assert client.delete(f"/api/recipe-categories/{key}").status_code == 204
    assert key not in [c["key"] for c in client.get("/api/recipe-categories").json()]


def test_reminder_options_and_icons(client):
    assert client.get("/api/reminder-options").json() == load_json("reminder_options.json")
    icon = client.get("/api/categories").json()[0]["icon"]
    r = client.get(f"/api/icons/{icon}")
    assert r.status_code == 200 and r.text.startswith("<svg")


def test_default_category_from_json(client):
    default = next(c["key"] for c in load_json("shopping_categories.json") if c.get("default"))
    assert client.post("/api/shopping", json={"name": "Coś"}).json()["category"] == default


def test_recurring_events(client):
    base = {"title": "Basen", "person": "dzieci", "start_date": "2027-01-29", "start_time": "17:00"}
    assert client.post("/api/events", json={**base, "recurrence": "once"}).status_code == 422
    assert client.post("/api/events", json={**base, "recurrence": "by_day_5"}).status_code == 422
    bad_until = {**base, "recurrence": "weekly", "repeat_until": "2027-01-01"}
    assert client.post("/api/events", json=bad_until).status_code == 422
    assert [o["key"] for o in client.get("/api/calendar/recurrences").json()] == [
        "weekly",
        "biweekly",
        "monthly",
        "bimonthly",
        "quarterly",
        "yearly",
    ]

    weekly = client.post("/api/events", json={**base, "recurrence": "weekly", "repeat_until": "2027-02-19"}).json()
    assert weekly["recurrence_label"] == "co tydzień"
    # Kilkudniowe, co miesiąc od 31. — dzień nie „ucieka” po krótszym miesiącu.
    client.post(
        "/api/events",
        json={
            "title": "Wyjazd",
            "person": "razem",
            "start_date": "2027-01-31",
            "end_date": "2027-02-01",
            "recurrence": "monthly",
        },
    )

    def occ(start, end):
        return [(e["title"], e["start_date"]) for e in client.get(f"/api/events?start={start}&end={end}").json()]

    assert occ("2027-02-01", "2027-03-31") == [
        ("Wyjazd", "2027-01-31"),  # zahacza o 1.02
        ("Basen", "2027-02-05"),
        ("Basen", "2027-02-12"),
        ("Basen", "2027-02-19"),  # repeat_until
        ("Wyjazd", "2027-02-28"),
        ("Wyjazd", "2027-03-31"),
    ]
    assert occ("2027-01-01", "2027-01-28") == []
    one = client.get("/api/events?start=2027-02-12&end=2027-02-12").json()[0]
    assert one["series_start"] == "2027-01-29" and one["start_date"] == "2027-02-12"

    # Edycja serii: bez powtarzania zostaje jedno wydarzenie.
    upd = {k: weekly[k] for k in ("title", "person", "start_date", "start_time")}
    client.put(f"/api/events/{weekly['id']}", json=upd)
    assert [t for t, _ in occ("2027-01-01", "2027-03-31")].count("Basen") == 1


def test_event_list(client):
    client.today.value = date(2027, 3, 10)
    client.post("/api/events", json={"title": "Stare", "person": "kamil", "start_date": "2027-01-05"})
    client.post("/api/events", json={"title": "Dentysta", "person": "martyna", "start_date": "2027-04-01"})
    client.post(
        "/api/events",
        json={"title": "Urodziny", "person": "razem", "start_date": "2020-03-20", "recurrence": "yearly"},
    )
    client.post(
        "/api/events",
        json={
            "title": "Kurs",
            "person": "kamil",
            "start_date": "2027-01-04",
            "recurrence": "weekly",
            "repeat_until": "2027-02-01",
        },
    )
    rows = [(e["title"], e["start_date"], e["past"], e["recurrence"]) for e in client.get("/api/events/list").json()]
    assert rows == [
        ("Stare", "2027-01-05", True, None),
        ("Kurs", "2027-02-01", True, "weekly"),  # seria skończona — ostatnie wystąpienie
        ("Urodziny", "2027-03-20", False, "yearly"),
        ("Dentysta", "2027-04-01", False, None),
    ]


def test_recurring_event_reminders(client):
    client.today.value = date(2027, 5, 4)  # wtorek; wydarzenie w piątki
    ev = client.post(
        "/api/events",
        json={
            "title": "Śmieci",
            "person": "razem",
            "start_date": "2027-01-08",
            "recurrence": "weekly",
            "reminder_days": 1,
        },
    ).json()
    assert client.get("/api/reminders").json() == []
    client.today.value = date(2027, 5, 13)  # dzień przed piątkiem 14.05
    assert [r["date"] for r in client.get("/api/reminders").json()] == ["2027-05-14"]
    client.post(f"/api/reminders/event/{ev['id']}/dismiss")
    assert client.get("/api/reminders").json() == []
    client.today.value = date(2027, 5, 17)  # powiadomienie o kolejnym wystąpieniu: dzień przed, 9:00
    plan = [n for n in client.get("/api/notifications").json() if n["title"] == "🔔 Śmieci"]
    assert [n["at"][:16] for n in plan] == ["2027-05-20T09:00"]
    client.today.value = date(2027, 5, 20)  # kolejne wystąpienie przypomina się znowu
    assert [r["date"] for r in client.get("/api/reminders").json()] == ["2027-05-21"]


def test_day_info(client):
    client.today.value = date(2026, 12, 24)
    info = client.get("/api/day-info").json()
    assert info["date"] == "2026-12-24"
    assert info["holidays"] == ["Wigilia Bożego Narodzenia"]
    assert info["name_days"] == ["Adam", "Ewa", "Ewelina"]
    assert "Grzegorz" in info["name_days_other"]

    def holidays(day):
        return client.get(f"/api/day-info?day={day}").json()["holidays"]

    assert holidays("2027-03-29") == ["Poniedziałek Wielkanocny"]  # Wielkanoc 28.03.2027
    assert holidays("2027-05-27") == ["Boże Ciało"]
    assert holidays("2024-12-24") == []  # Wigilia wolna od 2025
    assert holidays("2027-03-30") == []
    assert client.get("/api/day-info?day=2028-02-29").json()["name_days"]
