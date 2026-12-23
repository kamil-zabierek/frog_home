"""Spójność danych w app/data/*.json (kategorie, produkty, przepisy, czynności, osoby)."""

from app.constants import ICONS_DIR
from app.constants import load_json as load


def keys(items: list[dict]) -> list[str]:
    return [i["key"] for i in items]


def test_shopping_categories_unique():
    categories = keys(load("shopping_categories.json"))
    assert categories and len(categories) == len(set(categories))


def test_products_use_known_categories():
    categories = set(keys(load("shopping_categories.json")))
    products = load("products.json")
    assert set(products) <= categories
    names = [n.lower() for names in products.values() for n in names]
    assert names and len(names) == len(set(names)), "nazwy produktów muszą być unikalne"


def test_recipes_use_known_categories():
    categories = set(keys(load("recipe_categories.json")))
    for recipe in load("recipes.json"):
        assert recipe["title"] and recipe["category"] in categories


def test_calendar_people():
    people = load("calendar_people.json")
    assert len(keys(people)) == len(set(keys(people)))
    assert all(p["label"] and p["color"].startswith("#") for p in people)


def test_one_default_each():
    for name in ("shopping_categories.json", "calendar_people.json"):
        assert sum(bool(i.get("default")) for i in load(name)) == 1, name


def test_shopping_category_icons_exist():
    for c in load("shopping_categories.json"):
        assert (ICONS_DIR / c["icon"]).is_file(), c["icon"]


def test_recipe_categories_have_emoji():
    assert all(c["emoji"].strip() for c in load("recipe_categories.json"))


def test_reminder_options():
    days = [o["days"] for o in load("reminder_options.json")]
    assert days == sorted(set(days)) and all(d > 0 for d in days)
    assert all(o["label"] for o in load("reminder_options.json"))


def test_holidays():
    for h in load("holidays.json"):
        assert h["name"] and (("date" in h) != ("easter" in h)), h


def test_name_days_every_day_of_leap_year():
    from datetime import date, timedelta

    days = load("name_days.json")
    d = date(2028, 1, 1)
    while d.year == 2028:
        entry = days[f"{d.month:02d}-{d.day:02d}"]
        assert entry["main"], d
        d += timedelta(days=1)
    assert len(days) == 366
