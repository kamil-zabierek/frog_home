from datetime import date

from app.constants import INTERVALS
from app.schedule import add_months, chore_status, elapsed_phrase


def test_add_months_clamps_day():
    assert add_months(date(2026, 11, 30), 3) == date(2027, 2, 28)
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_elapsed_phrase():
    assert elapsed_phrase(1, 0) == "minął tydzień"
    assert elapsed_phrase(2, 0) == "minęły 2 tygodnie"
    assert elapsed_phrase(0, 1) == "minął miesiąc"
    assert elapsed_phrase(0, 3) == "minęły 3 miesiące"
    assert elapsed_phrase(0, 12) == "minął rok"


def test_quarterly_overdue_after_three_months():
    st = chore_status(
        "Czyszczenie zmywarki", INTERVALS["quarterly"], date(2026, 9, 1), date(2026, 1, 1), date(2026, 12, 2)
    )
    assert st.overdue and not st.done
    assert st.alert_title == "Wykonaj czyszczenie zmywarki"
    assert st.alert_subtitle == "Minęły 3 miesiące od ostatniej czynności"


def test_quarterly_not_overdue_yet():
    st = chore_status("X", INTERVALS["quarterly"], date(2026, 10, 1), date(2026, 1, 1), date(2026, 12, 22))
    assert st.done and not st.overdue
    assert st.due_date == date(2027, 1, 1)


def test_never_done_counts_from_creation():
    st = chore_status("X", INTERVALS["biweekly"], None, date(2026, 12, 22), date(2026, 12, 22))
    assert not st.overdue and not st.done
    st = chore_status("X", INTERVALS["biweekly"], None, date(2026, 12, 1), date(2026, 12, 22))
    assert st.overdue
    assert st.alert_subtitle == "Minęły 2 tygodnie od dodania czynności"


def test_deadline_alert_after_day():
    created = date(2026, 1, 1)
    st = chore_status("Płatność za przedszkole", INTERVALS["by_day_5"], None, created, date(2026, 12, 5))
    assert not st.overdue
    st = chore_status("Płatność za przedszkole", INTERVALS["by_day_5"], None, created, date(2026, 12, 11))
    assert st.overdue
    assert st.alert_title == "Wykonaj płatność za przedszkole"
    assert st.alert_subtitle == "Minął 5. dzień miesiąca"


def test_deadline_paid_this_month():
    created = date(2026, 1, 1)
    st = chore_status("X", INTERVALS["by_day_5"], date(2026, 12, 3), created, date(2026, 12, 11))
    assert st.done and not st.overdue
    assert st.due_date == date(2027, 1, 5)
    # last month's payment doesn't count
    st = chore_status("X", INTERVALS["by_day_5"], date(2026, 11, 3), created, date(2026, 12, 11))
    assert st.overdue


def test_deadline_chore_added_after_deadline_alerts_this_month():
    # Dodana 22.12, płatność „do 5.” niezaznaczona w grudniu → alert od razu.
    st = chore_status("X", INTERVALS["by_day_5"], None, date(2026, 12, 22), date(2026, 12, 22))
    assert st.overdue and not st.done
    assert st.due_date == date(2026, 12, 5)
    # Po zaznaczeniu — następny termin w styczniu.
    st = chore_status("X", INTERVALS["by_day_5"], date(2026, 12, 22), date(2026, 12, 22), date(2026, 12, 22))
    assert st.done and not st.overdue
    assert st.due_date == date(2027, 1, 5)


def test_manual_due_date_overrides_interval():
    created = date(2026, 12, 22)
    st = chore_status("Szczepienie Hesi", INTERVALS["yearly"], None, created, date(2026, 12, 22), date(2027, 10, 30))
    assert st.due_date == date(2027, 10, 30) and not st.overdue
    st = chore_status("Szczepienie Hesi", INTERVALS["yearly"], None, created, date(2027, 10, 30), date(2027, 10, 30))
    assert st.overdue
    assert st.alert_subtitle == "Termin: 30.10.2027"
