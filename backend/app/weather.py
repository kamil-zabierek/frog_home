"""Pogoda z Open-Meteo (https://open-meteo.com) — darmowe, otwarte API bez klucza.

Backend pośredniczy w zapytaniach i trzyma prognozę w pamięci przez kilka minut,
żeby odświeżanie strony co 15 s nie odpytywało Open-Meteo.
"""

import json
import time
import urllib.parse
import urllib.request

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import models
from .auth import require_admin
from .database import get_db

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
CACHE_SECONDS = 10 * 60
HOURS_AHEAD = 48
LOCATION_KEY = "weather_location"

router = APIRouter(prefix="/api/weather")
_cache: dict[tuple, tuple[float, dict]] = {}


def fetch_json(url: str, params: dict) -> dict:
    """GET z parametrami; osobna funkcja, żeby testy mogły ją podmienić."""
    full = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(full, headers={"User-Agent": "frog-home"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode())


class Location(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    region: str = Field(default="", max_length=120)  # województwo / kraj — do wyświetlenia


def get_location(db: Session) -> Location | None:
    row = db.get(models.AppSetting, LOCATION_KEY)
    return Location(**json.loads(row.value)) if row else None


def _forecast(loc: Location) -> dict:
    key = (round(loc.latitude, 3), round(loc.longitude, 3))
    cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    data = fetch_json(
        FORECAST_URL,
        {
            "latitude": loc.latitude,
            "longitude": loc.longitude,
            "timezone": "Europe/Warsaw",
            "forecast_days": 8,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
            "wind_speed_10m,precipitation,weather_code,is_day",
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code,is_day",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
            "precipitation_probability_max,sunrise,sunset",
        },
    )
    _cache[key] = (time.monotonic(), data)
    return data


def _shape(data: dict) -> dict:
    """Odpowiedź Open-Meteo (kolumny) → listy obiektów; godzinowa od bieżącej godziny."""
    current_hour = data["current"]["time"][:13]  # "RRRR-MM-DDTGG"
    h = data["hourly"]
    start = next((i for i, t in enumerate(h["time"]) if t[:13] >= current_hour), 0)
    hourly = [
        {
            "time": h["time"][i],
            "temperature": h["temperature_2m"][i],
            "precipitation": h["precipitation"][i],
            "precipitation_probability": h["precipitation_probability"][i],
            "weather_code": h["weather_code"][i],
            "is_day": bool(h["is_day"][i]),
        }
        for i in range(start, min(start + HOURS_AHEAD, len(h["time"])))
    ]
    d = data["daily"]
    daily = [
        {
            "date": d["time"][i],
            "weather_code": d["weather_code"][i],
            "temperature_max": d["temperature_2m_max"][i],
            "temperature_min": d["temperature_2m_min"][i],
            "precipitation_sum": d["precipitation_sum"][i],
            "precipitation_probability": d["precipitation_probability_max"][i],
            "sunrise": d["sunrise"][i],
            "sunset": d["sunset"][i],
        }
        for i in range(min(7, len(d["time"])))
    ]
    c = data["current"]
    current = {
        "time": c["time"],
        "temperature": c["temperature_2m"],
        "apparent_temperature": c["apparent_temperature"],
        "humidity": c["relative_humidity_2m"],
        "wind_speed": c["wind_speed_10m"],
        "precipitation": c["precipitation"],
        "weather_code": c["weather_code"],
        "is_day": bool(c["is_day"]),
    }
    return {"current": current, "hourly": hourly, "daily": daily}


@router.get("")
def weather(db: Session = Depends(get_db)):
    loc = get_location(db)
    if loc is None:
        return {"location": None}
    try:
        shaped = _shape(_forecast(loc))
    except Exception as exc:  # sieć, limit, zmiana formatu — pokażemy komunikat zamiast 500
        raise HTTPException(502, "Nie udało się pobrać prognozy z Open-Meteo") from exc
    return {"location": loc.model_dump(), **shaped}


@router.get("/search")
def search(q: str):
    """Wyszukiwanie miejscowości (geokodowanie Open-Meteo)."""
    if len(q.strip()) < 2:
        return []
    try:
        data = fetch_json(GEOCODING_URL, {"name": q.strip(), "count": 8, "language": "pl", "format": "json"})
    except Exception as exc:
        raise HTTPException(502, "Nie udało się wyszukać miejscowości") from exc
    return [
        Location(
            name=r["name"],
            latitude=r["latitude"],
            longitude=r["longitude"],
            region=", ".join(x for x in (r.get("admin1"), r.get("country")) if x),
        ).model_dump()
        for r in data.get("results", [])
    ]


@router.put("/location", dependencies=[Depends(require_admin)])
def set_location(loc: Location, db: Session = Depends(get_db)):
    row = db.get(models.AppSetting, LOCATION_KEY)
    if row is None:
        row = models.AppSetting(key=LOCATION_KEY, value="")
        db.add(row)
    row.value = loc.model_dump_json()
    db.commit()
    return loc
