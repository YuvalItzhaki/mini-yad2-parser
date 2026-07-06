"""Data processing layer.

Turns the raw gateway feed JSON into a list of normalized :class:`Listing`
objects.  Every field access is defensive so that missing fields or unexpected
structure never raise – they simply yield ``None`` for that field or skip the
offending record.
"""

from __future__ import annotations

import logging
from typing import Any, Iterable, Optional

from . import config
from .models import Listing

logger = logging.getLogger(__name__)


def _dig(data: Any, *path: str, default: Any = None) -> Any:
    """Safely walk a nested ``dict`` following ``path``.

    Returns ``default`` as soon as any step is missing or not a mapping, so a
    change in the page/response structure degrades gracefully instead of
    raising ``KeyError``/``TypeError``.
    """
    current = data
    for key in path:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
        if current is None:
            return default
    return current


def _iter_raw_listings(feed: dict) -> Iterable[dict]:
    """Yield raw listing dicts from the known feed buckets, de-duplicated."""
    data = feed.get("data") if isinstance(feed, dict) else None
    if not isinstance(data, dict):
        logger.warning("Feed payload has no 'data' object; treating as empty.")
        return

    seen: set[str] = set()
    for bucket in config.LISTING_BUCKETS:
        items = data.get(bucket)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            token = item.get("token")
            if token and token in seen:
                continue
            if token:
                seen.add(token)
            yield item


def _to_listing(raw: dict) -> Optional[Listing]:
    """Map a single raw listing dict to a :class:`Listing`.

    Returns ``None`` only if the record is so malformed that it cannot be
    identified at all (no token); everything else is best-effort.
    """
    token = raw.get("token")

    address = raw.get("address", {})
    details = raw.get("additionalDetails", {})

    listing = Listing(
        listing_id=str(token) if token is not None else None,
        price=_coerce_int(raw.get("price")),
        city=_dig(address, "city", "text"),
        street=_dig(address, "street", "text"),
        rooms=_coerce_number(details.get("roomsCount")),
        area_sqm=_coerce_number(details.get("squareMeter")),
        floor=_coerce_int(_dig(address, "house", "floor")),
        property_type=_dig(details, "property", "text"),
        url=config.ITEM_URL_TEMPLATE.format(token=token) if token else None,
        image_url=_dig(raw, "metaData", "coverImage"),
    )
    return listing


def extract_listings(feed: dict, limit: int = config.DEFAULT_LIMIT) -> list[Listing]:
    """Extract up to ``limit`` normalized listings from a raw feed payload.

    Handles empty result pages (returns ``[]``) and skips individual records
    that cannot be parsed, logging a warning for each.
    """
    listings: list[Listing] = []
    for raw in _iter_raw_listings(feed):
        if len(listings) >= limit:
            break
        try:
            listing = _to_listing(raw)
        except Exception as exc:  # never let one bad record abort the run
            logger.warning("Skipping malformed listing: %s", exc)
            continue
        if listing is not None:
            listings.append(listing)

    if not listings:
        logger.info("No listings found on this page.")
    return listings


def _coerce_int(value: Any) -> Optional[int]:
    """Best-effort conversion to ``int`` (handles strings like '2,540,000')."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    try:
        return int(float(str(value).replace(",", "").strip()))
    except (ValueError, TypeError):
        return None


def _coerce_number(value: Any) -> Optional[float]:
    """Best-effort conversion to a number, keeping ``int`` when whole."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(str(value).replace(",", "").strip())
    except (ValueError, TypeError):
        return None
    return int(num) if num.is_integer() else num
