SHOPPING_CATEGORIES: list[dict[str, str]] = [
    {"key": "owoce", "label": "Owoce"},
    {"key": "warzywa", "label": "Warzywa"},
    {"key": "konserwy", "label": "Konserwy i słoiki"},
    {"key": "przyprawy", "label": "Przyprawy"},
    {"key": "oleje", "label": "Oleje i sosy"},
    {"key": "napoje", "label": "Napoje"},
    {"key": "pieczywo", "label": "Pieczywo"},
    {"key": "makarony", "label": "Makarony"},
    {"key": "maki", "label": "Mąki"},
    {"key": "kawa_herbata", "label": "Kawa / herbata"},
    {"key": "nabial", "label": "Nabiał"},
    {"key": "mieso", "label": "Mięso"},
    {"key": "mrozonki", "label": "Mrożonki"},
    {"key": "ryby", "label": "Ryby"},
    {"key": "cukierki", "label": "Cukierki"},
    {"key": "chemia", "label": "Chemia domowa"},
    {"key": "inne", "label": "Inne"},
]
CATEGORY_KEYS = {c["key"] for c in SHOPPING_CATEGORIES}

RECIPE_CATEGORIES: list[dict[str, str]] = [
    {"key": "zupy", "label": "Zupy"},
    {"key": "ciasta", "label": "Ciasta, gofry, naleśniki"},
    {"key": "zapiekanki", "label": "Zapiekanki"},
]
RECIPE_CATEGORY_KEYS = {c["key"] for c in RECIPE_CATEGORIES}

# Periodic intervals: (label, weeks, months). Deadline intervals: (label, day of month).
PERIODIC_INTERVALS: dict[str, tuple[str, int, int]] = {
    "weekly": ("co tydzień", 1, 0),
    "biweekly": ("co dwa tygodnie", 2, 0),
    "monthly": ("co miesiąc", 0, 1),
    "bimonthly": ("co dwa miesiące", 0, 2),
    "quarterly": ("co trzy miesiące", 0, 3),
    "yearly": ("co roku", 0, 12),
}
DEADLINE_INTERVALS: dict[str, tuple[str, int]] = {
    "by_day_5": ("do 5. dnia miesiąca", 5),
    "by_day_10": ("do 10. dnia miesiąca", 10),
}
# Czynność jednorazowa: z terminem albo bez; po wykonaniu jest usuwana.
ONCE_INTERVAL = "once"
ONCE_LABEL = "jednorazowa"
INTERVAL_KEYS = set(PERIODIC_INTERVALS) | set(DEADLINE_INTERVALS) | {ONCE_INTERVAL}


def interval_options() -> list[dict[str, str]]:
    return (
        [{"key": ONCE_INTERVAL, "label": ONCE_LABEL}]
        + [{"key": k, "label": v[0]} for k, v in PERIODIC_INTERVALS.items()]
        + [{"key": k, "label": v[0]} for k, v in DEADLINE_INTERVALS.items()]
    )

# Kategorie kalendarza (osoby) — kolor używany w legendzie i na wydarzeniach.
CALENDAR_PEOPLE: list[dict[str, str]] = [
    {"key": "kamil", "label": "Kamil", "color": "#43a047"},
    {"key": "martyna", "label": "Martyna", "color": "#ec407a"},
    {"key": "dzieci", "label": "Dzieci", "color": "#1e88e5"},
    {"key": "hesia", "label": "Hesia", "color": "#8d6e63"},
    {"key": "razem", "label": "Razem", "color": "#fbc02d"},
]
PERSON_KEYS = {p["key"] for p in CALENDAR_PEOPLE}

# Przypomnienia: ile dni przed terminem pokazać pasek w kolorze kategorii.
REMINDER_DAYS = {1, 3, 5, 7, 14}
# Kolor przypomnienia czynności bez kategorii.
NO_PERSON_COLOR = "#607d8b"
