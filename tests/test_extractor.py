"""Unit tests for the data-processing layer.

Covers the three required scenarios:
    1. A listing with all fields present.
    2. A listing with missing fields.
    3. A page with no listings.

The tests run entirely on local fixtures – no network access required.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from yad2_parser.extractor import extract_listings, _to_listing, _coerce_int
from yad2_parser.models import Listing

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def sample_feed() -> dict:
    return load("feed_sample.json")


@pytest.fixture
def empty_feed() -> dict:
    return load("feed_empty.json")


# 1. Listing with all fields present -----------------------------------------

def test_listing_with_all_fields(sample_feed):
    listing = extract_listings(sample_feed)[0]

    assert isinstance(listing, Listing)
    assert listing.listing_id == "taiush3j"
    assert isinstance(listing.price, int) and listing.price > 0
    assert listing.city  # non-empty city string
    assert listing.street
    assert listing.rooms is not None
    assert listing.area_sqm is not None
    assert listing.floor is not None
    assert listing.property_type
    assert listing.url == "https://www.yad2.co.il/realestate/item/taiush3j"
    assert listing.image_url and listing.image_url.startswith("http")


# 2. Listing with missing fields ---------------------------------------------

def test_listing_with_missing_fields(sample_feed):
    # The second fixture record has street / squareMeter / floor / coverImage
    # removed, but still has an id and price.
    listing = extract_listings(sample_feed)[1]

    assert listing.listing_id == "zin1atvc"
    assert listing.street is None
    assert listing.area_sqm is None
    assert listing.floor is None
    assert listing.image_url is None
    # A missing field must not wipe out the fields that *are* present.
    assert listing.price is not None
    assert listing.city


def test_completely_empty_record_still_normalizes():
    # No token at all -> still returns a Listing full of Nones, no exception.
    listing = _to_listing({})
    assert isinstance(listing, Listing)
    assert listing.listing_id is None
    assert listing.url is None


# 3. Page with no listings ----------------------------------------------------

def test_empty_page_returns_no_listings(empty_feed):
    assert extract_listings(empty_feed) == []


def test_malformed_payload_returns_empty():
    # Structure change / garbage payload must degrade gracefully.
    assert extract_listings({}) == []
    assert extract_listings({"data": None}) == []
    assert extract_listings({"data": {"private": "not-a-list"}}) == []


# Extra: coercion + limit -----------------------------------------------------

def test_limit_is_respected(sample_feed):
    assert len(extract_listings(sample_feed, limit=1)) == 1


@pytest.mark.parametrize("value,expected", [
    ("2,540,000", 2540000),
    (2540000, 2540000),
    (93.0, 93),
    (None, None),
    ("not-a-number", None),
    (True, None),
])
def test_coerce_int(value, expected):
    assert _coerce_int(value) == expected
