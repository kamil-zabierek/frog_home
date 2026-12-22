"""Słowniki aplikacji wczytywane z app/data/*.json (kategorie, interwały, osoby, przypomnienia)."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
# Ikony kategorii zakupów (pliki wskazane polem "icon" w shopping_categories.json).
ICONS_DIR = DATA_DIR / "icons"


def load_json(name: str):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _default_key(items: list[dict]) -> str:
    """Klucz pozycji oznaczonej w pliku jako "default": true."""
    return next(i["key"] for i in items if i.get("default"))


SHOPPING_CATEGORIES: list[dict[str, str]] = load_json("shopping_categories.json")
CATEGORY_KEYS = {c["key"] for c in SHOPPING_CATEGORIES}
DEFAULT_CATEGORY = _default_key(SHOPPING_CATEGORIES)

# Czynność jednorazowa: z terminem albo bez; po wykonaniu jest usuwana.
ONCE_INTERVAL = "once"
# Interwały: jednorazowy, okresowe (co `weeks` tygodni / `months` miesięcy)
# i „do N. dnia miesiąca” (`by_day_of_month`). Kolejność z pliku = kolejność na liście.
INTERVALS: list[dict] = load_json("chore_intervals.json")
ONCE_LABEL = next(i["label"] for i in INTERVALS if i["key"] == ONCE_INTERVAL)
# (etykieta, tygodnie, miesiące)
PERIODIC_INTERVALS: dict[str, tuple[str, int, int]] = {
    i["key"]: (i["label"], i.get("weeks", 0), i.get("months", 0))
    for i in INTERVALS
    if "weeks" in i or "months" in i
}
# (etykieta, dzień miesiąca)
DEADLINE_INTERVALS: dict[str, tuple[str, int]] = {
    i["key"]: (i["label"], i["by_day_of_month"]) for i in INTERVALS if "by_day_of_month" in i
}
INTERVAL_KEYS = {i["key"] for i in INTERVALS}


def interval_options() -> list[dict[str, str]]:
    return [{"key": i["key"], "label": i["label"]} for i in INTERVALS]


# Kategorie kalendarza (osoby) — kolor używany w legendzie i na wydarzeniach.
CALENDAR_PEOPLE: list[dict[str, str]] = load_json("calendar_people.json")
PERSON_KEYS = {p["key"] for p in CALENDAR_PEOPLE}

# Przypomnienia: ile dni przed terminem pokazać pasek w kolorze kategorii.
REMINDER_OPTIONS: list[dict] = load_json("reminder_options.json")
REMINDER_DAYS = {o["days"] for o in REMINDER_OPTIONS}
# Kolor przypomnienia czynności bez kategorii.
NO_PERSON_COLOR = "#607d8b"
