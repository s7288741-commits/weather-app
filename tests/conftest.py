"""Test setup: a throwaway database and no real API calls."""
import os
import tempfile

# Must be set before the app is imported, so the tests never touch weather.db
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["OPENWEATHER_API_KEY"] = "test-key"
os.environ["YOUTUBE_API_KEY"] = ""  # tests never call the real YouTube API

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestClient(app)
