"""Unit tests for URL -> feed-request translation (no network access)."""

from __future__ import annotations

import pytest

from yad2_parser.fetcher import parse_target_url, FetchError


def test_slug_is_mapped_to_region():
    endpoint, params = parse_target_url(
        "https://www.yad2.co.il/realestate/forsale/tel-aviv-area"
    )
    assert endpoint.endswith("/realestate-feed/forsale/feed")
    assert params["region"] == "3"
    assert params["page"] == "1"


def test_explicit_query_params_are_forwarded():
    _, params = parse_target_url(
        "https://www.yad2.co.il/realestate/forsale/tel-aviv-area?city=5000&maxPrice=3000000"
    )
    assert params["city"] == "5000"
    assert params["maxPrice"] == "3000000"
    assert params["region"] == "3"


def test_disallowed_params_are_dropped():
    _, params = parse_target_url(
        "https://www.yad2.co.il/realestate/forsale/tel-aviv-area?propertyGroup=apartments"
    )
    assert "propertyGroup" not in params


def test_forrent_maps_to_rent_feed():
    endpoint, _ = parse_target_url(
        "https://www.yad2.co.il/realestate/forrent/tel-aviv-area"
    )
    assert endpoint.endswith("/realestate-feed/rent/feed")


def test_unknown_slug_falls_back_to_default_region():
    _, params = parse_target_url(
        "https://www.yad2.co.il/realestate/forsale/some-unknown-place"
    )
    assert params["region"]  # still produces a usable request


def test_non_yad2_url_is_rejected():
    with pytest.raises(FetchError):
        parse_target_url("https://example.com/whatever")
