"""Bieżąca data i czas w strefie aplikacji — jako zależności, żeby testy mogły je podmienić."""

from datetime import date, datetime

from .config import settings


def get_now() -> datetime:
    return datetime.now(settings.timezone)


def get_today() -> date:
    return get_now().date()
