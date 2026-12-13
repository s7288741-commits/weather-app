"""Checks on user input that Pydantic cannot do alone."""
from datetime import date, timedelta
from typing import Optional

from app.config import MAX_FORECAST_DAYS
from app.errors import InvalidInputError


def validate_date_range(start: date, end: date, today: Optional[date] = None) -> None:
    """The range must be in order and inside the free forecast window (today + 4 days)."""
    today = today or date.today()
    last_day = today + timedelta(days=MAX_FORECAST_DAYS - 1)

    if start > end:
        raise InvalidInputError("Start date must be on or before the end date.")
    if start < today:
        raise InvalidInputError(
            f"Start date cannot be in the past. Pick a date from {today} onwards."
        )
    if end > last_day:
        raise InvalidInputError(
            f"The free OpenWeather plan only forecasts {MAX_FORECAST_DAYS} days ahead. "
            f"Please choose an end date on or before {last_day}."
        )
