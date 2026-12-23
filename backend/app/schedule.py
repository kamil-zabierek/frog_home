"""Czysta logika dat: terminy czynności, wystąpienia wydarzeń cyklicznych, święta."""

import calendar
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta

from .constants import Interval


@dataclass(frozen=True)
class ChoreStatus:
    done: bool  # wykonana w bieżącym okresie
    due_date: date | None  # najbliższy (lub miniony) termin; None = jednorazowa bez terminu
    overdue: bool  # pokazać czerwony alert
    alert_title: str
    alert_subtitle: str


def add_months(d: date, months: int) -> date:
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def format_date(d: date) -> str:
    return f"{d.day}.{d.month:02d}.{d.year}"


def _plural(n: int, one: str, few: str, many: str) -> str:
    if n == 1:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def elapsed_phrase(weeks: int, months: int) -> str:
    """'minął tydzień', 'minęły 2 tygodnie', 'minęły 3 miesiące', 'minął rok'..."""
    if months == 12:
        return "minął rok"
    if weeks:
        n, words = weeks, ("tydzień", "tygodnie", "tygodni")
    else:
        n, words = months, ("miesiąc", "miesiące", "miesięcy")
    if n == 1:
        return f"minął {words[0]}"
    verb = "minęły" if _plural(n, "", "few", "many") == "few" else "minęło"
    return f"{verb} {n} {_plural(n, *words)}"


def alert_title(name: str) -> str:
    action = name[:1].lower() + name[1:] if name else name
    return f"Wykonaj {action}"


def chore_status(
    name: str,
    interval: Interval,
    last_done: date | None,
    created_on: date,
    today: date,
    due_override: date | None = None,
) -> ChoreStatus:
    title = alert_title(name)

    if due_override is not None:
        # Termin podany ręcznie ma pierwszeństwo przed interwałem (do najbliższego wykonania).
        overdue = today >= due_override
        return ChoreStatus(
            done=last_done is not None and not overdue,
            due_date=due_override,
            overdue=overdue,
            alert_title=title,
            alert_subtitle=f"Termin: {format_date(due_override)}",
        )

    if interval.is_once:
        # Jednorazowa bez terminu: nigdy nie jest „po terminie”, czeka na wykonanie.
        return ChoreStatus(done=False, due_date=None, overdue=False, alert_title=title, alert_subtitle="Bez terminu")

    if interval.is_deadline:
        day = interval.by_day_of_month
        month_start = today.replace(day=1)
        deadline = today.replace(day=day)
        done = last_done is not None and last_done >= month_start
        # Nieodznaczona w tym miesiącu po terminie → alert, także gdy czynność dodano po terminie
        # (użytkownik wie, czy płatność w tym miesiącu poszła).
        return ChoreStatus(
            done=done,
            due_date=add_months(deadline, 1) if done else deadline,
            overdue=not done and today > deadline,
            alert_title=title,
            alert_subtitle=f"Minął {day}. dzień miesiąca",
        )

    baseline = last_done or created_on
    due = baseline + timedelta(weeks=interval.weeks) if interval.weeks else add_months(baseline, interval.months)
    overdue = today >= due
    since = "od ostatniej czynności" if last_done else "od dodania czynności"
    return ChoreStatus(
        done=last_done is not None and not overdue,
        due_date=due,
        overdue=overdue,
        alert_title=title,
        alert_subtitle=f"{elapsed_phrase(interval.weeks, interval.months)} {since}".capitalize(),
    )


# ---------- Wydarzenia cykliczne ----------


def _months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + b.month - a.month


def occurrence_starts(first: date, interval: Interval, since: date) -> Iterator[date]:
    """Kolejne początki serii (od `first` co interwał), od pierwszego >= `since`; bez końca.

    Miesięczne liczone zawsze od pierwszej daty (31.01 → 28.02 → 31.03), żeby dzień nie „uciekał”.
    """
    if interval.weeks:
        step = 7 * interval.weeks
        k = max(0, (since - first).days // step)
    else:
        k = max(0, _months_between(first, since) // interval.months - 1)
    while True:
        start = first + timedelta(days=step * k) if interval.weeks else add_months(first, interval.months * k)
        if start >= since:
            yield start
        k += 1


def occurrences(
    first: date,
    last: date,
    interval: Interval | None,
    until: date | None,
    range_start: date,
    range_end: date,
) -> list[tuple[date, date]]:
    """Wystąpienia (początek, koniec) wydarzenia zahaczające o [range_start, range_end].

    `first`–`last` to pierwsze wystąpienie; `interval` None = wydarzenie jednorazowe;
    `until` = ostatni dzień, w którym może zacząć się wystąpienie.
    """
    if interval is None:
        return [(first, last)] if first <= range_end and last >= range_start else []
    length = last - first
    result = []
    for start in occurrence_starts(first, interval, range_start - length):
        if start > range_end or (until is not None and start > until):
            break
        result.append((start, start + length))
    return result


def next_occurrence(first: date, interval: Interval | None, until: date | None, since: date) -> date | None:
    """Najbliższy początek wystąpienia w dniu `since` lub później (None = seria się skończyła)."""
    if interval is None:
        return first if first >= since else None
    start = next(occurrence_starts(first, interval, since))
    return None if until is not None and start > until else start


# ---------- Święta ----------


def easter(year: int) -> date:
    """Niedziela Wielkanocna (kalendarz gregoriański, algorytm Meeusa/Jonesa/Butchera)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


def holidays_on(day: date, holidays: list[dict]) -> list[str]:
    """Nazwy świąt wypadających w danym dniu (`holidays` w formacie holidays.json)."""
    names = []
    for h in holidays:
        if day.year < h.get("since", 0):
            continue
        if "easter" in h:
            hit = day == easter(day.year) + timedelta(days=h["easter"])
        else:
            hit = f"{day.month:02d}-{day.day:02d}" == h["date"]
        if hit:
            names.append(h["name"])
    return names
