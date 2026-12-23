from datetime import date

from pydantic import BaseModel


class DayInfo(BaseModel):
    date: date
    holidays: list[str]  # święta państwowe (dni wolne od pracy)
    name_days: list[str]  # najpopularniejsze imiona
    name_days_other: list[str]  # pozostałe imiona tego dnia
