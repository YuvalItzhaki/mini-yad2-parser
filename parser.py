#!/usr/bin/env python3
"""Mini Yad2 Listings Parser – command-line entry point.

Retrieves real-estate listings from a single Yad2 page and saves them to
``output/listings.json`` and ``output/listings.csv``.

Usage:
    python parser.py --url "https://www.yad2.co.il/realestate/forsale/tel-aviv-area"

The three concerns are kept separate:
    * retrieval   -> yad2_parser.fetcher
    * processing  -> yad2_parser.extractor
    * persistence -> yad2_parser.persistence

This module only orchestrates them and handles user-facing output.
"""

from __future__ import annotations

import argparse
import logging
import sys

from yad2_parser import config
from yad2_parser.extractor import extract_listings
from yad2_parser.fetcher import FetchError, fetch_feed
from yad2_parser.persistence import save_all


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Retrieve Yad2 real-estate listings and export them to "
                    "JSON and CSV.",
    )
    parser.add_argument(
        "--url",
        required=True,
        help="Yad2 listings page URL, e.g. "
             "https://www.yad2.co.il/realestate/forsale/tel-aviv-area",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Directory for listings.json / listings.csv (default: output).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=config.DEFAULT_LIMIT,
        help=f"Maximum number of listings to save (default: {config.DEFAULT_LIMIT}).",
    )
    parser.add_argument(
        "--page",
        type=int,
        default=1,
        help="Page number to retrieve (default: 1).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    """Run the pipeline. Returns a process exit code."""
    try:
        feed = fetch_feed(args.url, page=args.page)
    except FetchError as exc:
        print(f"ERROR: could not retrieve listings – {exc}", file=sys.stderr)
        return 1

    listings = extract_listings(feed, limit=args.limit)

    json_path, csv_path = save_all(listings, args.output_dir)

    count = len(listings)
    if count == 0:
        print("No listings found on this page. "
              "Empty JSON/CSV files were still written.")
    else:
        print(f"Successfully parsed and saved {count} listing(s).")
    print(f"  JSON: {json_path}")
    print(f"  CSV:  {csv_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        return run(args)
    except Exception as exc:  # final safety net: no unhandled exceptions
        logging.getLogger(__name__).exception("Unexpected failure")
        print(f"ERROR: unexpected failure – {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
