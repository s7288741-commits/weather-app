"""One place that calls the OpenWeather API and handles its errors."""
import httpx

from app import config
from app.errors import WeatherServiceError

BASE_URL = "https://api.openweathermap.org"
TIMEOUT_SECONDS = 10


def call_openweather(path: str, params: dict):
    """GET an OpenWeather endpoint and return its JSON, or raise a friendly error."""
    if not config.OPENWEATHER_API_KEY:
        raise WeatherServiceError(
            "OpenWeather API key is missing. Add OPENWEATHER_API_KEY to your .env file."
        )

    try:
        response = httpx.get(
            BASE_URL + path,
            params={**params, "appid": config.OPENWEATHER_API_KEY},
            timeout=TIMEOUT_SECONDS,
        )
    except httpx.HTTPError:
        raise WeatherServiceError("Could not reach OpenWeather. Please try again in a moment.")

    if response.status_code == 401:
        raise WeatherServiceError(
            "OpenWeather rejected the API key. Check the key in .env "
            "(new keys can take up to 2 hours to activate)."
        )
    if response.status_code == 404:
        return None  # caller decides what "not found" means
    if response.status_code == 429:
        raise WeatherServiceError("Too many requests to OpenWeather. Please wait a minute.")
    if response.status_code >= 400:
        raise WeatherServiceError(f"OpenWeather returned an error ({response.status_code}).")

    return response.json()
