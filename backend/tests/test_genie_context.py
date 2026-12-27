import asyncio
from datetime import datetime

from app.genie import context


def line(fetch, city: str = "Pune") -> str:
    context._cache.clear()
    now = datetime(2026, 12, 27, 8, 30, tzinfo=context.IST)
    return asyncio.run(context.right_now(city, fetch=fetch, now=now))


def test_time_and_rain_are_reported() -> None:
    async def rain(lat: float, lng: float) -> dict:
        return {"temperature_2m": 22.4, "precipitation": 1.2}

    assert line(rain) == "Sunday 08:30 IST, breakfast time, weather raining, 22°C"


def test_weather_outage_still_gives_the_time() -> None:
    async def down(lat: float, lng: float) -> dict:
        raise TimeoutError

    assert line(down) == "Sunday 08:30 IST, breakfast time"


def test_meal_times_and_heat() -> None:
    assert [context.meal_time(h) for h in (8, 13, 17, 21, 2)] == [
        "breakfast", "lunch", "evening snack", "dinner", "late night"]
    assert context.describe_weather({"temperature_2m": 34, "precipitation": 0}) == "hot, 34°C"


def test_forecast_is_read() -> None:
    data = {"properties": {"timeseries": [{"data": {
        "instant": {"details": {"air_temperature": 21.6}},
        "next_1_hours": {"details": {"precipitation_amount": 0.4}},
    }}]}}
    assert context.describe_weather(context.read_forecast(data)) == "raining, 22°C"

