"""YouTube videos about a place, from the YouTube Data API v3 search endpoint.

Videos are a nice extra, so this module never raises: if the key is missing or
YouTube fails, it returns an empty list and the page shows the search link instead.
"""
import html
import logging

import httpx

from app import config

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
TIMEOUT_SECONDS = 10
MAX_VIDEOS = 3

logger = logging.getLogger(__name__)


def search_videos(place_name: str, max_results: int = MAX_VIDEOS) -> list:
    """Returns up to max_results videos as dicts: title, channel, url, thumbnail."""
    if not config.YOUTUBE_API_KEY:
        return []  # no key: the caller falls back to the YouTube search link

    try:
        response = httpx.get(
            SEARCH_URL,
            params={
                "part": "snippet",
                "q": f"{place_name} travel guide",
                "type": "video",
                "maxResults": max_results,
                "safeSearch": "moderate",
                "key": config.YOUTUBE_API_KEY,
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        items = response.json().get("items", [])
    except (httpx.HTTPError, ValueError) as error:
        # Bad key, quota used up, network down or a broken reply: log it and carry on
        logger.warning("YouTube search failed: %s", error)
        return []

    videos = []
    for item in items:
        video_id = item.get("id", {}).get("videoId")
        snippet = item.get("snippet", {})
        if not video_id:
            continue
        thumbnails = snippet.get("thumbnails", {})
        thumbnail = (thumbnails.get("medium") or thumbnails.get("default") or {}).get("url", "")
        videos.append({
            # YouTube sends titles HTML-escaped (e.g. &#39;), so turn them back into plain text
            "title": html.unescape(snippet.get("title", "")),
            "channel": html.unescape(snippet.get("channelTitle", "")),
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "thumbnail": thumbnail,
        })
    return videos[:max_results]
