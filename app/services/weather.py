"""Current weather and the 5-day forecast from OpenWeather."""
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import List

from app.errors import WeatherServiceError
from app.schemas import CurrentWeather, Location
from app.services.maps import build_links
from app.services.openweather import call_openweather
from app.services.youtube import search_videos


def get_current_weather(location: Location) -> CurrentWeather:
    data = call_openweather(
        "/data/2.5/weather",
        {"lat": location.latitude, "lon": location.longitude, "units": "metric"},
    )
    if not data:
        raise WeatherServiceError("No current weather available for this location.")

    main, sys = data["main"], data.get("sys", {})
    condition = data["weather"][0]
    return CurrentWeather(
        location=location,
        temperature=main["temp"],
        feels_like=main["feels_like"],
        temp_min=main["temp_min"],
        temp_max=main["temp_max"],
        humidity=main["humidity"],
        pressure=main["pressure"],
        wind_speed=data.get("wind", {}).get("speed", 0),
        description=condition["description"].capitalize(),
        icon_url=f"https://openweathermap.org/img/wn/{condition['icon']}@2x.png",
        sunrise=_to_datetime(sys.get("sunrise")),
        sunset=_to_datetime(sys.get("sunset")),
        links=build_links(location.name, location.latitude, location.longitude),
        videos=search_videos(location.name),
    )


def get_daily_temperatures(location: Location, start: date, end: date) -> List[dict]:
    """Groups the 3-hourly forecast into one summary per day between start and end."""
    data = call_openweather(
        "/data/2.5/forecast",
        {"lat": location.latitude, "lon": location.longitude, "units": "metric"},
    )
    if not data:
        raise WeatherServiceError("No forecast available for this location.")

    utc_offset = data.get("city", {}).get("timezone", 0)  # seconds from UTC
    readings_by_day = defaultdict(list)
    for item in data["list"]:
        # Use the place's local date, not UTC, so days line up with the location
        local_day = datetime.fromtimestamp(item["dt"] + utc_offset, tz=timezone.utc).date()
        if start <= local_day <= end:
            readings_by_day[local_day].append(item)

    if not readings_by_day:
        raise WeatherServiceError("The forecast has no data for the selected dates.")

    days = []
    for day in sorted(readings_by_day):
        readings = readings_by_day[day]
        temps = [r["main"]["temp"] for r in readings]
        descriptions = Counter(r["weather"][0]["description"] for r in readings)
        days.append({
            "day": day,
            "temp_min": round(min(r["main"]["temp_min"] for r in readings), 1),
            "temp_max": round(max(r["main"]["temp_max"] for r in readings), 1),
            "temp_avg": round(sum(temps) / len(temps), 1),
            "description": descriptions.most_common(1)[0][0],
        })
    return days


def _to_datetime(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc) if timestamp else None
