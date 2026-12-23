"""Słowniki aplikacji wczytywane z app/data/*.json (kategorie, interwały, osoby, przypomnienia)."""

import json
from dataclasses import dataclass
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
CATEGORY_KEYS = frozenset(c["key"] for c in SHOPPING_CATEGORIES)
DEFAULT_CATEGORY = _default_key(SHOPPING_CATEGORIES)

# Czynność jednorazowa: z terminem albo bez; po wykonaniu jest usuwana.
ONCE_INTERVAL = "once"


@dataclass(frozen=True)
class Interval:
    """Interwał czynności: jednorazowy, okresowy (co `weeks` tygodni / `months` miesięcy)
    albo „do N. dnia miesiąca” (`by_day_of_month`)."""

    key: str
    label: str
    weeks: int = 0
    months: int = 0
    by_day_of_month: int | None = None

    @property
    def is_once(self) -> bool:
        return self.key == ONCE_INTERVAL

    @property
    def is_deadline(self) -> bool:
        return self.by_day_of_month is not None

    @property
    def is_periodic(self) -> bool:
        return not self.is_once and not self.is_deadline


# Kolejność z pliku = kolejność na liście wyboru.
INTERVALS: dict[str, Interval] = {i["key"]: Interval(**i) for i in load_json("chore_intervals.json")}


def interval_options() -> list[dict[str, str]]:
    return [{"key": i.key, "label": i.label} for i in INTERVALS.values()]


# Powtarzanie wydarzeń w kalendarzu: te same interwały okresowe co w czynnościach.
RECURRENCES: dict[str, Interval] = {k: i for k, i in INTERVALS.items() if i.is_periodic}


def recurrence_options() -> list[dict[str, str]]:
    return [{"key": i.key, "label": i.label} for i in RECURRENCES.values()]


# Kategorie kalendarza (osoby) — kolor używany w legendzie i na wydarzeniach.
CALENDAR_PEOPLE: list[dict[str, str]] = load_json("calendar_people.json")
PERSON_KEYS = frozenset(p["key"] for p in CALENDAR_PEOPLE)
PERSON_COLORS = {p["key"]: p["color"] for p in CALENDAR_PEOPLE}
# Kolor przypomnienia czynności bez kategorii.
NO_PERSON_COLOR = "#607d8b"

# Przypomnienia: ile dni przed terminem pokazać pasek w kolorze kategorii.
REMINDER_OPTIONS: list[dict] = load_json("reminder_options.json")
REMINDER_DAYS = frozenset(o["days"] for o in REMINDER_OPTIONS)

# Święta państwowe (dni wolne od pracy): stała data "MM-DD" albo przesunięcie względem Wielkanocy.
HOLIDAYS: list[dict] = load_json("holidays.json")
# Imieniny: "MM-DD" → {"main": najpopularniejsze, "other": pozostałe}.
NAME_DAYS: dict[str, dict[str, list[str]]] = load_json("name_days.json")
