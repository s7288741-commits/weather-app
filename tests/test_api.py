"""End-to-end CRUD and export through the API, with fake weather data."""
from datetime import date, timedelta

import pytest

from app.errors import LocationNotFoundError
from app.schemas import Location
from app.services import geocoding, weather

TODAY = date.today()


@pytest.fixture(autouse=True)
def fake_services(monkeypatch):
    def fake_find(query):
        if query == "Atlantis":
            raise LocationNotFoundError("Could not find 'Atlantis'.")
        return Location(name=query.title(), country="IN", latitude=18.5, longitude=73.8)

    def fake_days(location, start, end):
        fake_days.calls += 1
        return [
            {"day": start + timedelta(days=i), "temp_min": 20, "temp_max": 30, "temp_avg": 25, "description": "clear sky"}
            for i in range((end - start).days + 1)
        ]

    fake_days.calls = 0
    monkeypatch.setattr(geocoding, "find_location", fake_find)
    monkeypatch.setattr(weather, "get_daily_temperatures", fake_days)
    return fake_days


def new_record(client, location="pune", days=2):
    return client.post("/api/records", json={
        "location": location,
        "start_date": str(TODAY),
        "end_date": str(TODAY + timedelta(days=days)),
    })


def test_info_shows_name_and_pm_accelerator(client):
    data = client.get("/api/info").json()
    assert data["author"] == "Shreyal Marathe"
    assert "PM Accelerator" in data["pm_accelerator"]


def test_full_crud_flow(client, fake_services):
    # CREATE
    res = new_record(client)
    assert res.status_code == 201
    record = res.json()
    assert record["location_name"] == "Pune"
    assert len(record["temperatures"]) == 3

    # READ
    assert len(client.get("/api/records").json()) == 1
    assert client.get(f"/api/records/{record['id']}").json()["id"] == record["id"]

    # UPDATE notes only: no new API call
    calls_before = fake_services.calls
    res = client.put(f"/api/records/{record['id']}", json={"notes": "trip plan"})
    assert res.json()["notes"] == "trip plan"
    assert fake_services.calls == calls_before

    # UPDATE location and dates: temperatures are fetched again
    res = client.put(f"/api/records/{record['id']}", json={"location": "mumbai", "end_date": str(TODAY)})
    assert res.json()["location_name"] == "Mumbai"
    assert len(res.json()["temperatures"]) == 1

    # DELETE
    assert client.delete(f"/api/records/{record['id']}").status_code == 204
    assert client.get(f"/api/records/{record['id']}").status_code == 404


def test_create_rejects_bad_dates(client):
    res = new_record(client, days=10)
    assert res.status_code == 400
    assert "5 days" in res.json()["detail"]


def test_create_rejects_unknown_location(client):
    res = new_record(client, location="Atlantis")
    assert res.status_code == 404
    assert client.get("/api/records").json() == []


def test_update_rejects_bad_dates(client):
    record = new_record(client).json()
    res = client.put(f"/api/records/{record['id']}", json={"start_date": str(TODAY - timedelta(days=3))})
    assert res.status_code == 400


def test_export_csv_and_json(client):
    new_record(client, days=1)

    csv_res = client.get("/api/export?format=csv")
    assert csv_res.headers["content-type"].startswith("text/csv")
    lines = csv_res.text.strip().splitlines()
    assert lines[0].startswith("record_id,location_query")
    assert len(lines) == 3  # header + 2 days

    json_res = client.get("/api/export?format=json")
    assert json_res.json()[0]["location_name"] == "Pune"

    assert client.get("/api/export?format=xml").status_code == 422
