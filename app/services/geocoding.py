"""Turns what the user typed into a real place with coordinates.

Supported inputs:
  - GPS coordinates:  "19.07, 72.87"
  - Zip/postal code:  "10001" or "400001,IN" (country code optional)
  - City:             "Pune" or "Paris, FR"
  - Landmark:         "Eiffel Tower" (falls back to OpenStreetMap search)
"""
import re
from typing import Optional

import httpx

from app.errors import InvalidInputError, LocationNotFoundError
from app.schemas import Location
from app.services.openweather import call_openweather

COORDS_PATTERN = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")
ZIP_PATTERN = re.compile(r"^\s*(\d{3,10})\s*(?:,\s*([A-Za-z]{2}))?\s*$")

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def find_location(query: str) -> Location:
    """Main entry point: works out the input type and returns a Location."""
    query = query.strip()
    if not query:
        raise InvalidInputError("Please enter a location.")

    coords = COORDS_PATTERN.match(query)
    if coords:
        return _from_coordinates(float(coords.group(1)), float(coords.group(2)))

    zip_match = ZIP_PATTERN.match(query)
    if zip_match:
        return _from_zip(zip_match.group(1), zip_match.group(2))

    return _from_name(query)


def _from_coordinates(lat: float, lon: float) -> Location:
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise InvalidInputError("Latitude must be between -90 and 90, longitude between -180 and 180.")

    # Reverse geocoding gives the coordinates a readable name
    results = call_openweather("/geo/1.0/reverse", {"lat": lat, "lon": lon, "limit": 1}) or []
    if results:
        place = results[0]
        return Location(
            name=place.get("name", f"{lat}, {lon}"),
            country=place.get("country", ""),
            state=place.get("state", ""),
            latitude=lat,
            longitude=lon,
        )
    # Valid coordinates with no named place (e.g. the ocean) are still allowed
    return Location(name=f"{lat}, {lon}", latitude=lat, longitude=lon)


def _from_zip(zip_code: str, country: Optional[str]) -> Location:
    # OpenWeather needs a country. Guess India for 6-digit PIN codes, otherwise the US.
    country = (country or ("IN" if len(zip_code) == 6 else "US")).upper()
    place = call_openweather("/geo/1.0/zip", {"zip": f"{zip_code},{country}"})
    if not place:
        raise LocationNotFoundError(
            f"Zip/postal code '{zip_code}' was not found in {country}. "
            "Try adding a country code, like 10001,US."
        )
    return Location(
        name=place["name"],
        country=place.get("country", country),
        latitude=place["lat"],
        longitude=place["lon"],
    )


def _from_name(query: str) -> Location:
    # 1) OpenWeather's geocoder knows cities and towns
    results = call_openweather("/geo/1.0/direct", {"q": query, "limit": 1}) or []
    if results:
        place = results[0]
        return Location(
            name=place["name"],
            country=place.get("country", ""),
            state=place.get("state", ""),
            latitude=place["lat"],
            longitude=place["lon"],
        )

    # 2) Landmarks and addresses: ask OpenStreetMap (free, no key needed)
    place = _search_openstreetmap(query)
    if place:
        return place

    raise LocationNotFoundError(
        f"Could not find '{query}'. Check the spelling or try a nearby city."
    )


def _search_openstreetmap(query: str) -> Optional[Location]:
    try:
        response = httpx.get(
            NOMINATIM_URL,
            params={"q": query, "format": "json", "limit": 1, "addressdetails": 1},
            headers={"User-Agent": "pmaccelerator-weather-app/1.0"},
            timeout=10,
        )
        response.raise_for_status()
        results = response.json()
    except (httpx.HTTPError, ValueError):
        return None  # landmark search is a bonus, so failures are not fatal

    if not results:
        return None
    place = results[0]
    return Location(
        name=place.get("name") or place["display_name"].split(",")[0],
        country=place.get("address", {}).get("country_code", "").upper(),
        latitude=float(place["lat"]),
        longitude=float(place["lon"]),
    )
