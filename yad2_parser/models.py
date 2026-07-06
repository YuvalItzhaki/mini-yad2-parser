"""Normalized data model shared across the retrieval, processing and
persistence layers."""

from __future__ import annotations

from dataclasses import dataclass, asdict, fields
from typing import Any, Optional


@dataclass
class Listing:
    """A single real-estate listing.

    Every field is optional: individual Yad2 listings frequently omit some
    details (e.g. a listing without a street or a floor).  Missing values are
    represented as ``None`` so that JSON/CSV output stays consistent and the
    two files always contain the same records.
    """

    listing_id: Optional[str] = None
    price: Optional[int] = None
    city: Optional[str] = None
    street: Optional[str] = None
    rooms: Optional[float] = None
    area_sqm: Optional[float] = None
    floor: Optional[int] = None
    property_type: Optional[str] = None
    url: Optional[str] = None
    image_url: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def field_names(cls) -> list[str]:
        """Column order used for both the JSON keys and the CSV header."""
        return [f.name for f in fields(cls)]
