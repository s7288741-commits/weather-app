"""Export saved records as CSV (one row per day) or JSON (nested)."""
import csv
import io
import json
from typing import List

from app.models import WeatherRecord
from app.schemas import RecordOut

CSV_COLUMNS = [
    "record_id", "location_query", "location_name", "country", "latitude", "longitude",
    "start_date", "end_date", "notes", "day", "temp_min_c", "temp_max_c", "temp_avg_c",
    "description",
]


def to_csv(records: List[WeatherRecord]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for r in records:
        for t in r.temperatures:
            writer.writerow([
                r.id, r.location_query, r.location_name, r.country, r.latitude, r.longitude,
                r.start_date, r.end_date, r.notes or "", t.day, t.temp_min, t.temp_max,
                t.temp_avg, t.description,
            ])
    return buffer.getvalue()


def to_json(records: List[WeatherRecord]) -> str:
    data = [RecordOut.model_validate(r).model_dump(mode="json") for r in records]
    return json.dumps(data, indent=2)
