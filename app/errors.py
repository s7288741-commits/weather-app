"""Friendly errors. main.py turns each one into a JSON response with its status code."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidInputError(AppError):
    status_code = 400


class LocationNotFoundError(AppError):
    status_code = 404


class RecordNotFoundError(AppError):
    status_code = 404


class WeatherServiceError(AppError):
    """OpenWeather (or another outside API) failed or is not configured."""
    status_code = 502
