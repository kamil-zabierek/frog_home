"""Pure date logic for chores: when a chore is due and what the alert says."""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta

from .constants import DEADLINE_INTERVALS, ONCE_INTERVAL, PERIODIC_INTERVALS


@dataclass
class ChoreStatus:
    done: bool  # done for the current period
    due_date: date | None  # when it is (or was) due next; None = jednorazowa bez terminu
    overdue: bool  # show the red alert
    alert_title: str
    alert_subtitle: str


def add_months(d: date, months: int) -> date:
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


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
    interval: str,
    last_done: date | None,
    created_on: date,
    today: date,
    due_override: date | None = None,
) -> ChoreStatus:
    title = alert_title(name)

    if interval not in PERIODIC_INTERVALS and interval not in DEADLINE_INTERVALS and interval != ONCE_INTERVAL:
        raise ValueError(f"Unknown interval: {interval}")

    if interval == ONCE_INTERVAL and due_override is None:
        # Jednorazowa bez terminu: nigdy nie jest „po terminie”, czeka na wykonanie.
        return ChoreStatus(done=False, due_date=None, overdue=False, alert_title=title, alert_subtitle="Bez terminu")

    if due_override is not None:
        # Termin podany ręcznie ma pierwszeństwo przed interwałem (do najbliższego wykonania).
        overdue = today >= due_override
        return ChoreStatus(
            done=last_done is not None and not overdue,
            due_date=due_override,
            overdue=overdue,
            alert_title=title,
            alert_subtitle=f"Termin: {due_override.day}.{due_override.month:02d}.{due_override.year}",
        )

    if interval in PERIODIC_INTERVALS:
        _, weeks, months = PERIODIC_INTERVALS[interval]
        baseline = last_done or created_on
        due = baseline + timedelta(weeks=weeks) if weeks else add_months(baseline, months)
        overdue = today >= due
        since = "od ostatniej czynności" if last_done else "od dodania czynności"
        subtitle = f"{elapsed_phrase(weeks, months)} {since}".capitalize()
        return ChoreStatus(
            done=last_done is not None and not overdue,
            due_date=due,
            overdue=overdue,
            alert_title=title,
            alert_subtitle=subtitle,
        )

    if interval in DEADLINE_INTERVALS:
        _, day = DEADLINE_INTERVALS[interval]
        month_start = today.replace(day=1)
        deadline = today.replace(day=day)
        done = last_done is not None and last_done >= month_start
        # Not ticked this month and the deadline has passed → alert, even for a chore added
        # after the deadline (the user knows whether this month's payment was made).
        overdue = not done and today > deadline
        due = add_months(deadline, 1) if done else deadline
        return ChoreStatus(
            done=done,
            due_date=due,
            overdue=overdue,
            alert_title=title,
            alert_subtitle=f"Minął {day}. dzień miesiąca",
        )

    raise ValueError(f"Unknown interval: {interval}")
