"""Czysta logika dat czynności: kiedy wypada termin i co mówi alert."""

import calendar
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
