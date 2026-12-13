"""YouTube videos, with the YouTube Data API replaced by fake responses."""
import httpx

from app.schemas import Location
from app.services import weather, youtube

FAKE_SEARCH = {
    "items": [
        {
            "id": {"kind": "youtube#video", "videoId": "abc123"},
            "snippet": {
                "title": "Pune Travel Guide &amp; Top 10 Places",
                "channelTitle": "Travel India",
                "thumbnails": {"medium": {"url": "https://i.ytimg.com/vi/abc123/mqdefault.jpg"}},
            },
        },
        {
            "id": {"kind": "youtube#video", "videoId": "def456"},
            "snippet": {"title": "Pune&#39;s best food", "channelTitle": "Foodie", "thumbnails": {}},
        },
        {"id": {"kind": "youtube#channel", "channelId": "xyz"}, "snippet": {"title": "Not a video"}},
    ]
}


class FakeResponse:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("GET", youtube.SEARCH_URL)
            raise httpx.HTTPStatusError("error", request=request, response=httpx.Response(self.status_code))

    def json(self):
        return self._data


def test_videos_are_parsed(monkeypatch):
    calls = []

    def fake_get(url, params, timeout):
        calls.append(params)
        return FakeResponse(200, FAKE_SEARCH)

    monkeypatch.setattr(youtube.config, "YOUTUBE_API_KEY", "yt-key")
    monkeypatch.setattr(youtube.httpx, "get", fake_get)

    videos = youtube.search_videos("Pune")

    assert calls[0]["q"] == "Pune travel guide" and calls[0]["key"] == "yt-key"
    assert calls[0]["type"] == "video" and calls[0]["maxResults"] == 3
    assert len(videos) == 2  # the channel result is skipped
    assert videos[0] == {
        "title": "Pune Travel Guide & Top 10 Places",
        "channel": "Travel India",
        "url": "https://www.youtube.com/watch?v=abc123",
        "thumbnail": "https://i.ytimg.com/vi/abc123/mqdefault.jpg",
    }
    assert videos[1]["title"] == "Pune's best food" and videos[1]["thumbnail"] == ""


def test_missing_key_returns_no_videos_without_calling_youtube(monkeypatch):
    def must_not_call(*args, **kwargs):
        raise AssertionError("YouTube should not be called without a key")

    monkeypatch.setattr(youtube.config, "YOUTUBE_API_KEY", "")
    monkeypatch.setattr(youtube.httpx, "get", must_not_call)
    assert youtube.search_videos("Pune") == []


def test_bad_key_or_quota_returns_no_videos(monkeypatch):
    monkeypatch.setattr(youtube.config, "YOUTUBE_API_KEY", "bad-key")
    monkeypatch.setattr(youtube.httpx, "get", lambda url, params, timeout: FakeResponse(403, {}))
    assert youtube.search_videos("Pune") == []


def test_network_error_returns_no_videos(monkeypatch):
    def offline(url, params, timeout):
        raise httpx.ConnectError("no internet")

    monkeypatch.setattr(youtube.config, "YOUTUBE_API_KEY", "yt-key")
    monkeypatch.setattr(youtube.httpx, "get", offline)
    assert youtube.search_videos("Pune") == []


FAKE_WEATHER = {
    "main": {"temp": 25, "feels_like": 26, "temp_min": 24, "temp_max": 27, "humidity": 60, "pressure": 1010},
    "weather": [{"description": "clear sky", "icon": "01d"}],
    "wind": {"speed": 3},
    "sys": {},
}


def _fake_place(query):
    return Location(name="Pune", country="IN", latitude=18.5, longitude=73.8)


def test_current_weather_api_includes_videos(client, monkeypatch):
    fake_videos = [{"title": "Pune guide", "channel": "C", "url": "https://www.youtube.com/watch?v=abc123", "thumbnail": ""}]
    monkeypatch.setattr(weather, "call_openweather", lambda path, params: FAKE_WEATHER)
    monkeypatch.setattr(weather, "search_videos", lambda name: fake_videos)
    monkeypatch.setattr("app.services.geocoding.find_location", _fake_place)

    data = client.get("/api/weather/current?location=Pune").json()

    assert data["videos"] == fake_videos
    assert "youtube.com/results" in data["links"]["youtube"]  # search link is still there


def test_current_weather_still_works_when_youtube_fails(client, monkeypatch):
    monkeypatch.setattr(weather, "call_openweather", lambda path, params: FAKE_WEATHER)
    monkeypatch.setattr("app.services.geocoding.find_location", _fake_place)
    monkeypatch.setattr(youtube.config, "YOUTUBE_API_KEY", "yt-key")

    def offline(url, params, timeout):
        raise httpx.ConnectError("no internet")

    monkeypatch.setattr(youtube.httpx, "get", offline)

    res = client.get("/api/weather/current?location=Pune")

    assert res.status_code == 200
    assert res.json()["videos"] == []
    assert "youtube.com/results" in res.json()["links"]["youtube"]
