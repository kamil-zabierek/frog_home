"""Wspólne typy pól: teksty przycinane ze spacji i wartości ze słowników (app/data/*.json)."""

from collections.abc import Collection
from datetime import time
from typing import Annotated, Literal

from pydantic import AfterValidator, PlainSerializer, StringConstraints

from ..constants import CATEGORY_KEYS, INTERVALS, PERSON_KEYS, RECURRENCES, REMINDER_DAYS


def text(max_length: int, min_length: int = 1):
    """Tekst bez spacji na brzegach; same spacje to pusty tekst (odrzucany przy min_length=1)."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


def _one_of(allowed: Collection, message: str):
    def check(value):
        if value not in allowed:
            raise ValueError(message.format(value))
        return value

    return AfterValidator(check)


ShoppingCategory = Annotated[str, _one_of(CATEGORY_KEYS, "Nieznana kategoria: {}")]
IntervalKey = Annotated[str, _one_of(INTERVALS, "Nieznany interwał: {}")]
RecurrenceKey = Annotated[str, _one_of(RECURRENCES, "Nieznane powtarzanie: {}")]
PersonKey = Annotated[str, _one_of(PERSON_KEYS, "Nieznana osoba: {}")]
ReminderDays = Annotated[
    int, _one_of(REMINDER_DAYS, "Przypomnienie: " + ", ".join(map(str, sorted(REMINDER_DAYS))) + " dni przed")
]
# Godzina w API zawsze jako "GG:MM".
HourMinute = Annotated[time, PlainSerializer(lambda t: t.strftime("%H:%M"), return_type=str)]

ItemKind = Literal["event", "chore"]
