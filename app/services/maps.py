"""Links for a place: Google Maps, a YouTube search page and an OpenStreetMap embed.

The YouTube search link is also the fallback when real videos (services/youtube.py) are not available.
"""
from urllib.parse import quote_plus


def build_links(name: str, lat: float, lon: float) -> dict:
    return {
        "google_maps": f"https://www.google.com/maps/search/?api=1&query={lat},{lon}",
        "youtube": f"https://www.youtube.com/results?search_query={quote_plus(name + ' travel guide')}",
        # A map that can be shown in an <iframe> without any API key
        "map_embed": (
            "https://www.openstreetmap.org/export/embed.html"
            f"?bbox={lon - 0.05},{lat - 0.05},{lon + 0.05},{lat + 0.05}"
            f"&layer=mapnik&marker={lat},{lon}"
        ),
    }
