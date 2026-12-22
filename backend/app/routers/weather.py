"""Pogoda dla zapisanej lokalizacji; lokalizację ustawia administrator."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..schemas.weather import Location
from ..security import require_admin
from ..services import weather as weather_service

router = APIRouter(prefix="/api/weather", tags=["weather"])

LOCATION_KEY = "weather_location"


def _location(db: Session) -> Location | None:
    row = db.get(models.AppSetting, LOCATION_KEY)
    return Location.model_validate(row.value) if row else None


@router.get("")
def weather(db: Session = Depends(get_db)):
    loc = _location(db)
    if loc is None:
        return {"location": None}
    try:
        forecast = weather_service.forecast(loc)
    except weather_service.WeatherError as exc:
        raise HTTPException(502, "Nie udało się pobrać prognozy z Open-Meteo") from exc
    return {"location": loc.model_dump(), **forecast}


@router.get("/search", response_model=list[Location])
def search(q: str):
    if len(q.strip()) < 2:
        return []
    try:
        return weather_service.search(q.strip())
    except weather_service.WeatherError as exc:
        raise HTTPException(502, "Nie udało się wyszukać miejscowości") from exc


@router.put("/location", response_model=Location, dependencies=[Depends(require_admin)])
def set_location(loc: Location, db: Session = Depends(get_db)):
    db.merge(models.AppSetting(key=LOCATION_KEY, value=loc.model_dump()))
    db.commit()
    return loc
