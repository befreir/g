import json
import logging
import urllib.parse
import urllib.request

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "shipment-tracker/1.0 (admin geocoding)"


def geocode(query):
    """Return (latitude, longitude) for a place name, or None if not found."""
    query = (query or "").strip()
    if not query:
        return None
    url = NOMINATIM_URL + "?" + urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            results = json.load(response)
    except Exception:
        logger.exception("Geocoding failed for %r", query)
        return None
    if not results:
        return None
    return float(results[0]["lat"]), float(results[0]["lon"])
