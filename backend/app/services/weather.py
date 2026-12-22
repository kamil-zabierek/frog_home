"""Pogoda z Open-Meteo (https://open-meteo.com) — darmowe, otwarte API bez klucza.

Backend pośredniczy w zapytaniach i trzyma prognozę w pamięci przez kilka minut,
żeby częste odświeżanie strony nie odpytywało Open-Meteo.
"""

import time

import httpx2

from ..config import settings
from ..schemas.weather import Location

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
CACHE_SECONDS = 10 * 60
HOURS_AHEAD = 48
DAYS_AHEAD = 7

_cache: dict[tuple[float, float], tuple[float, dict]] = {}


class WeatherError(Exception):
    """Open-Meteo niedostępne albo zwróciło coś nieoczekiwanego."""


def fetch_json(url: str, params: dict) -> dict:
    """GET z parametrami; osobna funkcja, żeby testy mogły ją podmienić."""
    response = httpx2.get(url, params=params, headers={"User-Agent": "frog-home"}, timeout=10)
    response.raise_for_status()
    return response.json()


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
            "timezone": settings.app_timezone,
            "forecast_days": DAYS_AHEAD + 1,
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
        for i in range(min(DAYS_AHEAD, len(d["time"])))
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


def forecast(loc: Location) -> dict:
    try:
        return _shape(_forecast(loc))
    except (httpx2.HTTPError, OSError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise WeatherError from exc


def search(query: str) -> list[Location]:
    """Wyszukiwanie miejscowości (geokodowanie Open-Meteo)."""
    try:
        data = fetch_json(GEOCODING_URL, {"name": query, "count": 8, "language": "pl", "format": "json"})
        return [
            Location(
                name=r["name"],
                latitude=r["latitude"],
                longitude=r["longitude"],
                region=", ".join(x for x in (r.get("admin1"), r.get("country")) if x),
            )
            for r in data.get("results", [])
        ]
    except (httpx2.HTTPError, OSError, KeyError, TypeError, ValueError) as exc:
        raise WeatherError from exc
