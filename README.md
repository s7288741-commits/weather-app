# Weather App (Backend) by Shreyal Marathe

Tech Assessment 2 for the **PM Accelerator** AI Engineer Internship.

> **About PM Accelerator:** Product Manager Accelerator is a career program that helps people at
> every stage, from students to directors, grow in product management, engineering and AI through
> hands-on projects, coaching and community.

A FastAPI + SQLite app that shows the current weather for any location and lets you save,
view, edit, delete and export forecast temperatures for a date range.

## Features

| Requirement | How it is done |
|---|---|
| Any kind of location | City (`Pune`), zip/PIN (`10001`, `400001,IN`), GPS (`18.52, 73.85`), landmark (`Eiffel Tower`), or the browser's "Use my location" button |
| Current weather | Temperature, feels like, min/max, humidity, wind, pressure, sunrise/sunset, icon |
| CREATE | Location + date range. The date range is validated, the place is checked with a geocoder, then daily min/max/avg temperatures are stored |
| READ | List all saved records or get one by id |
| UPDATE | Change location, dates or notes. New location/dates are validated again and the temperatures re-fetched |
| DELETE | Removes a record and its daily temperatures |
| Export | CSV (one row per day) and JSON |
| Extra APIs | OpenStreetMap search for landmarks, embedded OpenStreetMap map, Google Maps link, and the top 3 YouTube videos for the place (YouTube Data API v3) |
| Error handling | Friendly JSON messages for bad dates, unknown places, a missing/invalid API key, rate limits and network failures |

## APIs used

- OpenWeather Geocoding: `/geo/1.0/direct`, `/geo/1.0/zip`, `/geo/1.0/reverse`
- OpenWeather Current Weather: `/data/2.5/weather`
- OpenWeather 5-day / 3-hour Forecast: `/data/2.5/forecast` (grouped into one summary per day)
- OpenStreetMap Nominatim (landmark fallback, no key needed)
- YouTube Data API v3: `/youtube/v3/search` (top 3 travel videos for the place, optional key)

**Date limit:** the free OpenWeather plan only forecasts about 5 days ahead, so date ranges must
be between today and today + 4 days. Other ranges get a clear error message.

## How to run

Requires Python 3.9+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # Windows: copy .env.example .env
# open .env and paste your OpenWeather API key (and, optionally, your YouTube API key)

uvicorn app.main:app --reload
```

Then open:
- **http://127.0.0.1:8000** for the web page
- **http://127.0.0.1:8000/docs** for interactive API docs (Swagger)

Run the tests (no API key or internet needed, OpenWeather and YouTube are faked):

```bash
pytest
```

## API endpoints

| Method | Path | What it does |
|---|---|---|
| GET | `/api/info` | Author name and PM Accelerator description |
| GET | `/api/weather/current?location=Pune` | Current weather, map/YouTube links and top YouTube videos |
| POST | `/api/records` | Create: `{"location", "start_date", "end_date", "notes"}` |
| GET | `/api/records` | Read all records |
| GET | `/api/records/{id}` | Read one record |
| PUT | `/api/records/{id}` | Update any of the fields above |
| DELETE | `/api/records/{id}` | Delete a record |
| GET | `/api/export?format=csv` or `json` | Download all records |

## Project structure

```
app/
  main.py          API routes only
  config.py        settings from .env, author name, PM Accelerator text
  database.py      SQLite connection
  models.py        tables: weather_records, daily_temperatures
  schemas.py       request/response shapes (Pydantic)
  crud.py          create/read/update/delete logic
  validation.py    date range checks
  errors.py        friendly error types
  export.py        CSV and JSON export
  services/
    openweather.py one place that calls OpenWeather and handles its errors
    geocoding.py   turns any location text into coordinates
    weather.py     current weather and daily forecast summaries
    maps.py        Google Maps, YouTube search and map embed links
    youtube.py     top YouTube videos for a place (never crashes the app)
  static/index.html simple web page for the demo
tests/             unit and API tests
```

## YouTube videos (optional)

The current weather also shows the top 3 YouTube videos for the place, with title,
channel and thumbnail. They come from the YouTube Data API v3 `search` endpoint.

The key is **optional**. If `YOUTUBE_API_KEY` is empty, or YouTube fails (wrong key, daily quota
used up, no internet), the weather still loads, `videos` is an empty list, and the page shows
the **Videos on YouTube** search link instead.

To get a free key:
1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and create a project.
2. Open **APIs & Services → Library**, search for **YouTube Data API v3** and click **Enable**.
3. Open **APIs & Services → Credentials → Create credentials → API key** and copy the key.
4. Paste it into `.env` as `YOUTUBE_API_KEY=...` and restart the server.

The free quota allows about 100 searches a day, which is plenty for a demo. After that the app simply falls back to the search link until the next day.

Example response part:

```json
"videos": [
  {"title": "Pune Travel Guide", "channel": "Travel India",
   "url": "https://www.youtube.com/watch?v=abc123",
   "thumbnail": "https://i.ytimg.com/vi/abc123/mqdefault.jpg"}
]
```

## Security

The API keys are read from `.env`, which is listed in `.gitignore` and never committed.
`.env.example` shows the format.
