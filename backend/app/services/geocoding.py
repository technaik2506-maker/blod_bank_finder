import logging
import threading
import time
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.exceptions import (
    AmbiguousLocationError,
    BadRequestError,
    GeocodingUnavailableError,
    LocationNotFoundError,
)
from app.utils.geo import calculate_haversine_km

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GeocodingResult:
    latitude: float
    longitude: float
    display_name: str


class GeocodingProvider(Protocol):
    def geocode(self, query: str) -> GeocodingResult: ...


class NominatimGeocodingProvider:
    """OpenStreetMap Nominatim geocoding adapter with caching and rate limiting."""

    NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"

    def __init__(
        self,
        *,
        user_agent: str,
        country_code: str = "in",
        timeout_seconds: float = 8.0,
        cache_ttl_seconds: int = 3600,
        min_interval_seconds: float = 1.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._user_agent = user_agent
        self._country_code = country_code
        self._timeout_seconds = timeout_seconds
        self._cache_ttl_seconds = cache_ttl_seconds
        self._min_interval_seconds = min_interval_seconds
        self._client = http_client

        self._cache: dict[str, tuple[float, GeocodingResult]] = {}
        self._lock = threading.Lock()
        self._last_request_monotonic: float = 0.0

    def geocode(self, query: str) -> GeocodingResult:
        normalized = " ".join(query.strip().split())
        if len(normalized) < 2:
            raise BadRequestError(
                "Location query must contain at least 2 characters.",
                error_code="INVALID_LOCATION_QUERY",
            )

        cache_key = normalized.lower()
        now_mono = time.monotonic()

        if self._cache_ttl_seconds > 0:
            with self._lock:
                cached = self._cache.get(cache_key)
                if cached and (now_mono - cached[0]) < self._cache_ttl_seconds:
                    return cached[1]

        results = self._fetch_nominatim(normalized)
        if not results:
            raise LocationNotFoundError(
                f"No geographical coordinates found for '{normalized}'. "
                "Please verify the city name or pincode, or use GPS.",
            )

        selected = self._select_or_reject_ambiguous(normalized, results)

        if self._cache_ttl_seconds > 0:
            with self._lock:
                self._cache[cache_key] = (time.monotonic(), selected)

        return selected

    def _fetch_nominatim(self, query: str) -> list[dict]:
        with self._lock:
            if self._min_interval_seconds > 0 and self._last_request_monotonic > 0:
                elapsed = time.monotonic() - self._last_request_monotonic
                if elapsed < self._min_interval_seconds:
                    time.sleep(self._min_interval_seconds - elapsed)
            self._last_request_monotonic = time.monotonic()

        params = {
            "q": query,
            "format": "jsonv2",
            "limit": 5,
            "addressdetails": 1,
        }
        if self._country_code:
            params["countrycodes"] = self._country_code

        headers = {
            "User-Agent": self._user_agent,
            "Accept": "application/json",
        }

        try:
            if self._client is not None:
                response = self._client.get(
                    self.NOMINATIM_SEARCH_URL,
                    params=params,
                    headers=headers,
                    timeout=self._timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self._timeout_seconds) as client:
                    response = client.get(
                        self.NOMINATIM_SEARCH_URL,
                        params=params,
                        headers=headers,
                    )
        except httpx.TimeoutException as exc:
            logger.warning("Geocoding request timed out for query=%r", query)
            raise GeocodingUnavailableError(
                "Geocoding service timed out. Please retry or use GPS location."
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("Geocoding HTTP error for query=%r: %s", query, type(exc).__name__)
            raise GeocodingUnavailableError(
                "Unable to reach geocoding service. Please retry or use GPS location."
            ) from exc

        if response.status_code == 429:
            raise GeocodingUnavailableError(
                "Geocoding rate limit reached. Please wait a moment or use GPS location."
            )
        if response.status_code >= 500:
            raise GeocodingUnavailableError(
                "Geocoding provider is temporarily unavailable."
            )
        if response.status_code != 200:
            raise GeocodingUnavailableError(
                f"Geocoding provider returned unexpected status {response.status_code}."
            )

        payload = response.json()
        if not isinstance(payload, list):
            raise GeocodingUnavailableError("Unexpected response format from geocoding provider.")
        return payload

    def _select_or_reject_ambiguous(
        self, query: str, candidates: list[dict]
    ) -> GeocodingResult:
        parsed: list[tuple[float, GeocodingResult]] = []
        for item in candidates:
            try:
                lat = float(item["lat"])
                lon = float(item["lon"])
                display = str(item.get("display_name") or query)
                importance = float(item.get("importance") or 0.0)
                parsed.append(
                    (
                        importance,
                        GeocodingResult(
                            latitude=lat,
                            longitude=lon,
                            display_name=display,
                        ),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

        if not parsed:
            raise LocationNotFoundError(
                f"No valid coordinates returned for '{query}'."
            )

        parsed.sort(key=lambda pair: pair[0], reverse=True)
        top_imp, top_res = parsed[0]

        # If multiple far-apart places match a non-numeric query with near-equal importance,
        # flag ambiguity so the seeker can include state/district.
        if len(parsed) > 1 and not query.replace(" ", "").isdigit():
            second_imp, second_res = parsed[1]
            separation_km = calculate_haversine_km(
                top_res.latitude,
                top_res.longitude,
                second_res.latitude,
                second_res.longitude,
            )
            if separation_km > 50.0 and abs(top_imp - second_imp) < 0.03:
                suggestions = [
                    {"display_name": res.display_name}
                    for _, res in parsed[:4]
                ]
                raise AmbiguousLocationError(
                    f"Multiple locations matched '{query}'. Please include state or pincode.",
                    details=suggestions,
                )

        return top_res


def get_geocoding_provider(settings: Settings) -> GeocodingProvider:
    """Factory creating the configured geocoding provider adapter."""
    provider = settings.GEOCODING_PROVIDER.strip().lower()
    if provider == "nominatim":
        return NominatimGeocodingProvider(
            user_agent=settings.GEOCODING_USER_AGENT,
            country_code=settings.GEOCODING_COUNTRY_CODE,
            timeout_seconds=settings.GEOCODING_TIMEOUT_SECONDS,
            cache_ttl_seconds=settings.GEOCODING_CACHE_TTL_SECONDS,
            min_interval_seconds=settings.GEOCODING_MIN_INTERVAL_SECONDS,
        )
    raise ValueError(f"Unsupported GEOCODING_PROVIDER: {settings.GEOCODING_PROVIDER}")
