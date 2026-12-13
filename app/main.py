"""Weather App by Shreyal Marathe: API routes only. The logic lives in the other modules."""
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app import config, crud, export
from app.database import Base, engine, get_db
from app.errors import AppError
from app.schemas import CurrentWeather, RecordCreate, RecordOut, RecordUpdate
from app.services import geocoding, weather

Base.metadata.create_all(bind=engine)  # creates the tables on first run

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="Weather App by Shreyal Marathe",
    description="PM Accelerator Tech Assessment: current weather, saved forecasts with CRUD, and export.",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError):
    """Every friendly error becomes JSON like {"detail": "..."} with the right status code."""
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/info")
def info():
    return {"author": config.APP_AUTHOR, "pm_accelerator": config.PM_ACCELERATOR_INFO}


# ---------- Current weather ----------

@app.get("/api/weather/current", response_model=CurrentWeather)
def current_weather(location: str = Query(..., min_length=1, description="City, zip, 'lat,lon' or landmark")):
    place = geocoding.find_location(location)
    return weather.get_current_weather(place)


# ---------- CRUD for saved records ----------

@app.post("/api/records", response_model=RecordOut, status_code=201)
def create_record(data: RecordCreate, db: Session = Depends(get_db)):
    return crud.create_record(db, data)


@app.get("/api/records", response_model=List[RecordOut])
def list_records(db: Session = Depends(get_db)):
    return crud.list_records(db)


@app.get("/api/records/{record_id}", response_model=RecordOut)
def get_record(record_id: int, db: Session = Depends(get_db)):
    return crud.get_record(db, record_id)


@app.put("/api/records/{record_id}", response_model=RecordOut)
def update_record(record_id: int, data: RecordUpdate, db: Session = Depends(get_db)):
    return crud.update_record(db, record_id, data)


@app.delete("/api/records/{record_id}", status_code=204)
def delete_record(record_id: int, db: Session = Depends(get_db)):
    crud.delete_record(db, record_id)
    return Response(status_code=204)


# ---------- Export ----------

@app.get("/api/export")
def export_records(format: str = Query("json", pattern="^(csv|json)$"), db: Session = Depends(get_db)):
    records = crud.list_records(db)
    if format == "csv":
        body, media_type = export.to_csv(records), "text/csv"
    else:
        body, media_type = export.to_json(records), "application/json"
    return Response(
        content=body,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename=weather_records.{format}"},
    )
