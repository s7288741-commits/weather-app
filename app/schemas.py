"""Shapes of the data the API accepts and returns (validated by Pydantic)."""
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Location(BaseModel):
    """A place the geocoder found."""
    name: str
    country: str = ""
    state: str = ""
    latitude: float
    longitude: float


class Video(BaseModel):
    """One YouTube video about the place."""
    title: str
    channel: str = ""
    url: str
    thumbnail: str = ""


class CurrentWeather(BaseModel):
    location: Location
    temperature: float
    feels_like: float
    temp_min: float
    temp_max: float
    humidity: int
    pressure: int
    wind_speed: float
    description: str
    icon_url: str
    sunrise: Optional[datetime] = None
    sunset: Optional[datetime] = None
    links: dict  # Google Maps, YouTube search, map embed
    videos: List[Video] = []  # empty if there is no YouTube key or YouTube failed


class RecordCreate(BaseModel):
    location: str = Field(..., min_length=1, max_length=200, examples=["Mumbai"])
    start_date: date
    end_date: date
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("location")
    @classmethod
    def location_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Location cannot be empty")
        return value.strip()


class RecordUpdate(BaseModel):
    """Every field is optional: only send what you want to change."""
    location: Optional[str] = Field(None, min_length=1, max_length=200)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)


class DailyTemperatureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day: date
    temp_min: float
    temp_max: float
    temp_avg: float
    description: str


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    location_query: str
    location_name: str
    country: str
    latitude: float
    longitude: float
    start_date: date
    end_date: date
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    temperatures: List[DailyTemperatureOut]
