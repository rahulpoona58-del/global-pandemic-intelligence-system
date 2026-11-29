"""
Resilient HTTP extraction client for public health data endpoints.
Handles timeouts, exponential backoff, HTTP 429 Retry-After rate limits,
HTML redirect/error guards, and UTF-8 BOM stripping.
"""
from __future__ import annotations

import json
import logging
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional

logger = logging.getLogger("HealthDataHTTPClient")


class IngestionTransportError(Exception):
    """Base error for HTTP ingestion transport failures."""


class IngestionTimeoutError(IngestionTransportError):
    """Raised when an upstream health feed times out across retry attempts."""


class IngestionHTTPError(IngestionTransportError):
    """Raised when an upstream health feed returns a non-retryable or exhausted HTTP error."""


class IngestionRateLimitError(IngestionTransportError):
    """Raised when an upstream health feed returns HTTP 429 or throttles requests."""


class IngestionInvalidResponseError(IngestionTransportError):
    """Raised when a response has unexpected content type (e.g., HTML error/redirect page) or corrupt syntax."""


@dataclass
class HTTPFetchResult:
    url: str
    final_url: str
    status_code: int
    content_type: str
    raw_bytes: bytes
    text: str
    parsed_json: Optional[Any] = None


class HealthDataHTTPClient:
    """HTTP helper tailored for WHO, OWID, CDC, and other public health APIs/CSVs."""

    DEFAULT_HEADERS = {
        "User-Agent": "GPIS-PublicHealth-Pipeline/1.0 (+https://github.com/gpis)",
        "Accept": "application/json, text/csv, text/plain;q=0.9, */*;q=0.8",
    }

    @classmethod
    def fetch(
        cls,
        url: str,
        *,
        expected_format: str = "csv",  # "csv" | "json" | "any"
        timeout: float = 10.0,
        retries: int = 3,
        initial_delay: float = 1.0,
        max_retry_after: float = 10.0,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> HTTPFetchResult:
        """
        Fetches a remote public health URL with bounded retries, rate-limit handling,
        and payload validation.
        """
        headers = dict(cls.DEFAULT_HEADERS)
        if extra_headers:
            headers.update(extra_headers)

        delay = initial_delay
        last_exc: Optional[Exception] = None

        for attempt in range(retries):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout) as response:
                    status_code = getattr(response, "status", 200)
                    final_url = response.geturl()
                    content_type = (response.headers.get("Content-Type") or "").lower()
                    raw_bytes = response.read()

                text = raw_bytes.decode("utf-8-sig", errors="replace")
                cls._validate_payload_shape(text, content_type, expected_format, final_url)

                parsed_json = None
                if expected_format == "json":
                    try:
                        parsed_json = json.loads(text)
                    except json.JSONDecodeError as exc:
                        raise IngestionInvalidResponseError(
                            f"Invalid JSON payload from {final_url}: {exc}"
                        ) from exc

                return HTTPFetchResult(
                    url=url,
                    final_url=final_url,
                    status_code=status_code,
                    content_type=content_type,
                    raw_bytes=raw_bytes,
                    text=text,
                    parsed_json=parsed_json,
                )

            except IngestionInvalidResponseError:
                # Invalid content/redirect is non-transient; fail cleanly without useless retries
                raise
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code == 429:
                    retry_after_raw = exc.headers.get("Retry-After") if exc.headers else None
                    wait_seconds = cls._parse_retry_after(retry_after_raw, delay, max_retry_after)
                    logger.warning(
                        "Rate limited (HTTP 429) from %s (attempt %d/%d). Waiting %.2fs.",
                        url,
                        attempt + 1,
                        retries,
                        wait_seconds,
                    )
                    if attempt == retries - 1:
                        raise IngestionRateLimitError(
                            f"HTTP 429 Rate Limit from {url} after {retries} attempts."
                        ) from exc
                    time.sleep(wait_seconds)
                    delay = min(max_retry_after, delay * 2)
                    continue

                if exc.code in (500, 502, 503, 504) and attempt < retries - 1:
                    logger.warning(
                        "Upstream server error HTTP %d from %s (attempt %d/%d). Retrying in %.2fs.",
                        exc.code,
                        url,
                        attempt + 1,
                        retries,
                        delay,
                    )
                    time.sleep(delay)
                    delay = min(max_retry_after, delay * 2)
                    continue

                raise IngestionHTTPError(
                    f"HTTP {exc.code} error fetching {url}: {exc.reason}"
                ) from exc

            except Exception as exc:
                last_exc = exc
                if attempt < retries - 1:
                    logger.warning(
                        "Network/transport failure fetching %s (attempt %d/%d): %s. Retrying in %.2fs.",
                        url,
                        attempt + 1,
                        retries,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    delay = min(max_retry_after, delay * 2)
                    continue

        is_timeout = isinstance(last_exc, (TimeoutError, socket.timeout)) or (
            isinstance(last_exc, urllib.error.URLError)
            and isinstance(getattr(last_exc, "reason", None), (TimeoutError, socket.timeout))
        ) or "timed out" in str(last_exc).lower()
        if is_timeout:
            raise IngestionTimeoutError(
                f"Timed out fetching {url} after {retries} attempts: {last_exc}"
            ) from last_exc
        if isinstance(last_exc, urllib.error.HTTPError):
            raise IngestionHTTPError(
                f"HTTP {last_exc.code} error fetching {url} after {retries} attempts: {last_exc.reason}"
            ) from last_exc
        raise IngestionTransportError(
            f"Failed to fetch {url} after {retries} attempts: {last_exc}"
        ) from last_exc

    @staticmethod
    def _parse_retry_after(header_value: Optional[str], fallback: float, max_wait: float) -> float:
        if not header_value:
            return min(max_wait, fallback)
        try:
            return min(max_wait, max(0.1, float(header_value.strip())))
        except ValueError:
            return min(max_wait, fallback)

    @staticmethod
    def _validate_payload_shape(text: str, content_type: str, expected_format: str, final_url: str) -> None:
        stripped = text.lstrip()
        if not stripped:
            raise IngestionInvalidResponseError(f"Empty response payload received from {final_url}")

        looks_like_html = (
            "text/html" in content_type
            or stripped[:40].lower().startswith("<!doctype html")
            or stripped[:40].lower().startswith("<html")
        )
        if expected_format in ("csv", "json") and looks_like_html:
            raise IngestionInvalidResponseError(
                f"Expected {expected_format.upper()} payload from {final_url}, but received HTML page."
            )
