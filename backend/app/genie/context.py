"""The time and weather in the user's city, so Genie can suggest food that suits them."""
import time
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

IST = timezone(timedelta(hours=5, minutes=30))  # every supported city is in India
CITIES = {
    "Bengaluru": (12.97, 77.59), "Chennai": (13.08, 80.27), "Delhi": (28.61, 77.21),
    "Hyderabad": (17.39, 78.49), "Mumbai": (19.08, 72.88), "Pune": (18.52, 73.86),
}
URL = "https://api.open-meteo.com/v1/forecast"  # free, no key
_cache: dict[str, tuple[float, str]] = {}

Fetch = Callable[[float, float], Awaitable[dict]]


def meal_time(hour: int) -> str:
    if 5 <= hour < 11:
        return "breakfast"
    if 11 <= hour < 16:
        return "lunch"
    if 16 <= hour < 19:
        return "evening snack"
    if 19 <= hour < 23:
        return "dinner"
    return "late night"


def describe_weather(current: dict) -> str:
    temperature = round(current["temperature_2m"])
    if current.get("precipitation", 0) > 0:
        feel = "raining"
    elif temperature >= 30:
        feel = "hot"
    elif temperature <= 18:
        feel = "cold"
    else:
        feel = "mild"
    return f"{feel}, {temperature}°C"


async def _fetch(lat: float, lng: float) -> dict:
    import httpx

    async with httpx.AsyncClient(timeout=5) as client:
        response = await client.get(URL, params={
            "latitude": lat, "longitude": lng, "current": "temperature_2m,precipitation",
        })
    response.raise_for_status()
    return response.json()["current"]


async def right_now(city: str, fetch: Fetch = _fetch, now: Optional[datetime] = None) -> str:
    """One line for the prompt. Weather is left out if it cannot be fetched."""
    now = now or datetime.now(IST)
    line = f"{now:%A %H:%M} IST, {meal_time(now.hour)} time"
    if city not in CITIES:
        return line
    saved_at, weather = _cache.get(city, (0.0, ""))
    if not saved_at or time.monotonic() - saved_at > (1800 if weather else 120):
        try:
            weather = describe_weather(await fetch(*CITIES[city]))
        except Exception as error:  # a weather outage must never stop an order
            print(f"Weather failed for {city}: {type(error).__name__}: {str(error)[:200]}", flush=True)
            weather = ""
        _cache[city] = (time.monotonic(), weather)
    return f"{line}, weather {weather}" if weather else line
