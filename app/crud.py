"""Create, Read, Update, Delete for saved weather records."""
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import RecordNotFoundError
from app.models import DailyTemperature, WeatherRecord
from app.schemas import RecordCreate, RecordUpdate
from app.services import geocoding, weather
from app.validation import validate_date_range


def create_record(db: Session, data: RecordCreate) -> WeatherRecord:
    # 1) check the dates, 2) check the place really exists, 3) fetch and store temperatures
    validate_date_range(data.start_date, data.end_date)
    location = geocoding.find_location(data.location)

    record = WeatherRecord(location_query=data.location, notes=data.notes)
    _fill_weather(record, data.location, location, data.start_date, data.end_date)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_records(db: Session) -> List[WeatherRecord]:
    return list(db.scalars(select(WeatherRecord).order_by(WeatherRecord.id.desc())))


def get_record(db: Session, record_id: int) -> WeatherRecord:
    record = db.get(WeatherRecord, record_id)
    if record is None:
        raise RecordNotFoundError(f"Record {record_id} does not exist.")
    return record


def update_record(db: Session, record_id: int, data: RecordUpdate) -> WeatherRecord:
    record = get_record(db, record_id)
    changes = data.model_dump(exclude_unset=True)

    if "notes" in changes:
        record.notes = changes["notes"]

    # A new location or new dates means the stored temperatures must be fetched again
    if {"location", "start_date", "end_date"} & changes.keys():
        query = changes.get("location") or record.location_query
        start = changes.get("start_date") or record.start_date
        end = changes.get("end_date") or record.end_date

        validate_date_range(start, end)
        location = geocoding.find_location(query)
        _fill_weather(record, query, location, start, end)

    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, record_id: int) -> None:
    record = get_record(db, record_id)
    db.delete(record)  # its daily temperatures are deleted too (cascade)
    db.commit()


def _fill_weather(record, query, location, start, end) -> None:
    """Copies the place and its daily forecast onto the record."""
    days = weather.get_daily_temperatures(location, start, end)

    record.location_query = query
    record.location_name = location.name
    record.country = location.country
    record.latitude = location.latitude
    record.longitude = location.longitude
    record.start_date = start
    record.end_date = end
    record.temperatures = [DailyTemperature(**day) for day in days]
