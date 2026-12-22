SHOPPING_CATEGORIES: list[dict[str, str]] = [
    {"key": "owoce", "label": "Owoce"},
    {"key": "warzywa", "label": "Warzywa"},
    {"key": "konserwy", "label": "Konserwy"},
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
INTERVAL_KEYS = set(PERIODIC_INTERVALS) | set(DEADLINE_INTERVALS)


def interval_options() -> list[dict[str, str]]:
    return [{"key": k, "label": v[0]} for k, v in PERIODIC_INTERVALS.items()] + [
        {"key": k, "label": v[0]} for k, v in DEADLINE_INTERVALS.items()
    ]
