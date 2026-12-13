"""Database tables.

weather_records: one saved search (a location plus a date range).
daily_temperatures: one row per day in that range, linked to its record.
"""
from datetime import date, datetime, timezone
from typing import List, Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class WeatherRecord(Base):
    __tablename__ = "weather_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    location_query: Mapped[str] = mapped_column(String(200))  # what the user typed
    location_name: Mapped[str] = mapped_column(String(200))   # what the API matched
    country: Mapped[str] = mapped_column(String(10), default="")
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now
    )

    # Deleting a record also deletes its daily temperatures
    temperatures: Mapped[List["DailyTemperature"]] = relationship(
        back_populates="record", cascade="all, delete-orphan", order_by="DailyTemperature.day"
    )


class DailyTemperature(Base):
    __tablename__ = "daily_temperatures"

    id: Mapped[int] = mapped_column(primary_key=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("weather_records.id"))
    day: Mapped[date] = mapped_column(Date)
    temp_min: Mapped[float] = mapped_column(Float)
    temp_max: Mapped[float] = mapped_column(Float)
    temp_avg: Mapped[float] = mapped_column(Float)
    description: Mapped[str] = mapped_column(String(100), default="")

    record: Mapped[WeatherRecord] = relationship(back_populates="temperatures")
