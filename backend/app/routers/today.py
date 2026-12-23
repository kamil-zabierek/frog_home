"""Ekran „Dziś”: święta państwowe i imieniny (pogodę, wydarzenia i czynności frontend bierze z ich endpointów)."""

from datetime import date

from fastapi import APIRouter, Depends

from ..clock import get_today
from ..constants import HOLIDAYS, NAME_DAYS
from ..schedule import holidays_on
from ..schemas.today import DayInfo

router = APIRouter(prefix="/api", tags=["today"])


@router.get("/day-info", response_model=DayInfo)
def day_info(day: date | None = None, today: date = Depends(get_today)):
    """Święta i imieniny w dniu `day` (domyślnie dziś)."""
    day = day or today
    names = NAME_DAYS.get(f"{day.month:02d}-{day.day:02d}", {})
    return DayInfo(
        date=day,
        holidays=holidays_on(day, HOLIDAYS),
        name_days=names.get("main", []),
        name_days_other=names.get("other", []),
    )
