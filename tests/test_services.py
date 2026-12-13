"""Geocoding and weather logic, with OpenWeather replaced by fake responses."""
from datetime import date, datetime, timezone

import pytest

from app.errors import InvalidInputError, LocationNotFoundError, WeatherServiceError
from app.schemas import Location
from app.services import geocoding, openweather, weather


def test_coordinates_are_detected(monkeypatch):
    monkeypatch.setattr(geocoding, "call_openweather", lambda path, params: [{"name": "Pune", "country": "IN"}])
    place = geocoding.find_location("18.52, 73.85")
    assert place.name == "Pune" and place.latitude == 18.52


def test_coordinates_out_of_range():
    with pytest.raises(InvalidInputError):
        geocoding.find_location("123, 73")


def test_six_digit_zip_defaults_to_india(monkeypatch):
    calls = []

    def fake(path, params):
        calls.append((path, params))
        return {"name": "Mumbai", "country": "IN", "lat": 18.9, "lon": 72.8}

    monkeypatch.setattr(geocoding, "call_openweather", fake)
    assert geocoding.find_location("400001").name == "Mumbai"
    assert calls[0] == ("/geo/1.0/zip", {"zip": "400001,IN"})


def test_unknown_place_is_not_found(monkeypatch):
    monkeypatch.setattr(geocoding, "call_openweather", lambda path, params: [])
    monkeypatch.setattr(geocoding, "_search_openstreetmap", lambda q: None)
    with pytest.raises(LocationNotFoundError):
        geocoding.find_location("Nowhereville123")


def test_landmark_falls_back_to_openstreetmap(monkeypatch):
    monkeypatch.setattr(geocoding, "call_openweather", lambda path, params: [])
    monkeypatch.setattr(
        geocoding, "_search_openstreetmap",
        lambda q: Location(name="Eiffel Tower", country="FR", latitude=48.86, longitude=2.29),
    )
    assert geocoding.find_location("Eiffel Tower").country == "FR"


def test_missing_api_key_gives_friendly_error(monkeypatch):
    monkeypatch.setattr(openweather.config, "OPENWEATHER_API_KEY", "")
    with pytest.raises(WeatherServiceError, match="API key is missing"):
        openweather.call_openweather("/data/2.5/weather", {})


def _reading(when: datetime, temp: float, desc: str) -> dict:
    return {
        "dt": int(when.timestamp()),
        "main": {"temp": temp, "temp_min": temp - 1, "temp_max": temp + 1},
        "weather": [{"description": desc}],
    }


def test_forecast_is_grouped_by_day(monkeypatch):
    utc = timezone.utc
    fake_forecast = {
        "city": {"timezone": 0},
        "list": [
            _reading(datetime(2026, 12, 11, 9, tzinfo=utc), 20, "clear sky"),
            _reading(datetime(2026, 12, 11, 15, tzinfo=utc), 24, "clear sky"),
            _reading(datetime(2026, 12, 12, 9, tzinfo=utc), 18, "light rain"),
            _reading(datetime(2026, 12, 13, 9, tzinfo=utc), 30, "outside range"),
        ],
    }
    monkeypatch.setattr(weather, "call_openweather", lambda path, params: fake_forecast)
    place = Location(name="Test", latitude=0, longitude=0)

    days = weather.get_daily_temperatures(place, date(2026, 12, 11), date(2026, 12, 12))

    assert [d["day"] for d in days] == [date(2026, 12, 11), date(2026, 12, 12)]
    assert days[0]["temp_avg"] == 22 and days[0]["temp_min"] == 19 and days[0]["temp_max"] == 25
    assert days[1]["description"] == "light rain"
