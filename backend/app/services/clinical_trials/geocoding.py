"""Free-text location -> (lat, lon) via OpenStreetMap Nominatim.

Fails soft: any no-match, timeout, or error returns `None` so the caller can
still search trials without a geo filter, rather than blocking the request.
Nominatim's usage policy requires a real identifying `User-Agent` and no more
than ~1 req/sec, which is fine for this single-lookup-per-request use case.
"""
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def geocode_location(location: str) -> tuple[float, float] | None:
    settings = get_settings()
    try:
        response = httpx.get(
            settings.nominatim_base_url,
            params={"q": location, "format": "jsonv2", "limit": 1},
            headers={"User-Agent": settings.nominatim_user_agent},
            timeout=5.0,
        )
        response.raise_for_status()
        results = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Geocoding failed for location %r: %s", location, exc)
        return None

    if not results:
        logger.info("Geocoding found no match for location %r", location)
        return None

    try:
        return float(results[0]["lat"]), float(results[0]["lon"])
    except (KeyError, ValueError, TypeError) as exc:
        logger.warning("Unexpected geocoding response for %r: %s", location, exc)
        return None
