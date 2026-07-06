"""Data persistence layer: write listings to JSON and CSV.

Both writers share the same field order and are driven by the same list of
:class:`Listing` objects, guaranteeing the two files always contain the same
records.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Sequence

from .models import Listing

logger = logging.getLogger(__name__)


def save_json(listings: Sequence[Listing], path: str | Path) -> Path:
    """Write ``listings`` to a UTF-8 JSON file (Hebrew kept readable)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    records = [listing.to_dict() for listing in listings]
    with path.open("w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)
    logger.info("Wrote %d listing(s) to %s", len(records), path)
    return path


def save_csv(listings: Sequence[Listing], path: str | Path) -> Path:
    """Write ``listings`` to a CSV file.

    The header is always written (even for zero listings) so the file is valid
    and self-describing.  ``utf-8-sig`` is used so Hebrew displays correctly in
    Excel.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = Listing.field_names()
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for listing in listings:
            writer.writerow(listing.to_dict())
    logger.info("Wrote %d listing(s) to %s", len(listings), path)
    return path


def save_all(
    listings: Sequence[Listing],
    output_dir: str | Path = "output",
) -> tuple[Path, Path]:
    """Write both ``listings.json`` and ``listings.csv`` into ``output_dir``."""
    output_dir = Path(output_dir)
    json_path = save_json(listings, output_dir / "listings.json")
    csv_path = save_csv(listings, output_dir / "listings.csv")
    return json_path, csv_path
