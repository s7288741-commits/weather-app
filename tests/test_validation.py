from datetime import date, timedelta

import pytest

from app.errors import InvalidInputError
from app.validation import validate_date_range

TODAY = date(2026, 12, 11)


def test_valid_range():
    validate_date_range(TODAY, TODAY + timedelta(days=4), today=TODAY)


def test_start_after_end():
    with pytest.raises(InvalidInputError, match="before the end date"):
        validate_date_range(TODAY + timedelta(days=2), TODAY, today=TODAY)


def test_start_in_past():
    with pytest.raises(InvalidInputError, match="past"):
        validate_date_range(TODAY - timedelta(days=1), TODAY, today=TODAY)


def test_end_beyond_free_forecast():
    with pytest.raises(InvalidInputError, match="5 days ahead"):
        validate_date_range(TODAY, TODAY + timedelta(days=5), today=TODAY)
