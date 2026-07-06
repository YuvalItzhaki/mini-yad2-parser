"""Data retrieval layer.

Responsible for turning a human-facing Yad2 URL into a gateway feed request and
returning the raw JSON payload.  All network concerns (retries, timeouts,
anti-bot detection, HTTP errors) live here so the rest of the pipeline only ever
deals with plain Python data.
"""

from __future__ import annotations

import json
import logging
from urllib.parse import urlparse, parse_qs

from curl_cffi import requests
from curl_cffi.requests.exceptions import RequestException

from . import config

logger = logging.getLogger(__name__)


class FetchError(RuntimeError):
    """Raised when listings could not be retrieved from Yad2."""


def parse_target_url(url: str) -> tuple[str, dict[str, str]]:
    """Translate a Yad2 web URL into ``(feed_endpoint, query_params)``.

    Examples
    --------
    ``https://www.yad2.co.il/realestate/forsale/tel-aviv-area``
        -> endpoint ``.../realestate-feed/forsale/feed``, params ``{region: 3}``

    The URL may also carry explicit query parameters (``?city=5000``); any that
    the feed API is known to accept are forwarded as-is.
    """
    parsed = urlparse(url)
    if not parsed.scheme or "yad2" not in (parsed.netloc or ""):
        raise FetchError(f"Not a valid Yad2 URL: {url!r}")

    segments = [s for s in parsed.path.split("/") if s]
    # Expected shape: /realestate/<category>/<area-slug>
    category = "forsale"
    slug = None
    if "realestate" in segments:
        idx = segments.index("realestate")
        rest = segments[idx + 1:]
        if rest:
            category = rest[0]
        if len(rest) > 1:
            slug = rest[1]

    feed_category = config.CATEGORY_TO_FEED.get(category, "forsale")
    endpoint = f"{config.GATEWAY_BASE}/{feed_category}/feed"

    # Start from any explicitly supplied, feed-accepted query parameters.
    raw_qs = parse_qs(parsed.query)
    params: dict[str, str] = {
        key: values[0]
        for key, values in raw_qs.items()
        if key in config.ALLOWED_FEED_PARAMS and values
    }

    # ``region`` is required by the API; derive it from the slug if not given.
    if "region" not in params:
        if slug and slug in config.SLUG_TO_REGION:
            params["region"] = str(config.SLUG_TO_REGION[slug])
        else:
            if slug:
                logger.warning(
                    "Unknown area slug %r; falling back to region=%s. "
                    "Results may be from a different area.",
                    slug, config.DEFAULT_REGION,
                )
            params["region"] = str(config.DEFAULT_REGION)

    params.setdefault("page", "1")
    return endpoint, params


def fetch_feed(
    url: str,
    *,
    page: int = 1,
    timeout: int = 30,
    retries: int = 3,
) -> dict:
    """Fetch and return the raw feed JSON for ``url``.

    Uses ``curl_cffi`` with a real Chrome TLS fingerprint, which is enough to
    get past the gateway without any API key.  Raises :class:`FetchError` on
    network failure, non-JSON responses, anti-bot pages or HTTP errors.
    """
    endpoint, params = parse_target_url(url)
    params["page"] = str(page)

    headers = {
        "Accept": "application/json",
        "Referer": "https://www.yad2.co.il/realestate/forsale",
        "Accept-Language": "he-IL,he;q=0.9,en;q=0.8",
    }

    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            logger.info("Fetching listings (attempt %d/%d) %s params=%s",
                        attempt, retries, endpoint, params)
            response = requests.get(
                endpoint,
                params=params,
                headers=headers,
                impersonate="chrome",
                timeout=timeout,
            )
        except RequestException as exc:  # network / TLS / DNS errors
            last_error = exc
            logger.warning("Network error on attempt %d: %s", attempt, exc)
            continue

        if response.status_code != 200:
            last_error = FetchError(
                f"Yad2 returned HTTP {response.status_code}: "
                f"{response.text[:200]!r}"
            )
            logger.warning("%s", last_error)
            # A 4xx is deterministic – retrying will not help.
            if 400 <= response.status_code < 500:
                break
            continue

        text = response.text
        if _looks_like_antibot(text):
            last_error = FetchError(
                "Received an anti-bot challenge page instead of listing data."
            )
            logger.warning("%s", last_error)
            continue

        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            last_error = FetchError(f"Response was not valid JSON: {exc}")
            logger.warning("%s", last_error)
            continue

    raise FetchError(
        f"Failed to retrieve listings after {retries} attempt(s): {last_error}"
    )


def _looks_like_antibot(text: str) -> bool:
    """Heuristic detection of a Radware/anti-bot loader page."""
    snippet = text[:2000].lower()
    markers = ("radware page", "shieldsquare", "px-captcha", "are you human",
               "validate.perfdrive", "<!doctype html")
    return any(marker in snippet for marker in markers)
