# Mini Yad2 Listings Parser

A small, layered Python tool that retrieves real-estate listings from a single
[Yad2](https://www.yad2.co.il) page and exports them to **JSON** and **CSV**.

```bash
python parser.py --url "https://www.yad2.co.il/realestate/forsale/tel-aviv-area"
```

## How it works

The public Yad2 listing pages are served behind a **Radware anti-bot loader**,
so scraping the rendered HTML is unreliable. The site's front-end, however,
loads its data from a public **gateway feed API** (`gw.yad2.co.il`) that returns
clean JSON. This parser talks to that API using
[`curl_cffi`](https://github.com/lexiforest/curl_cffi) with a real Chrome TLS
fingerprint — no API key or secret required.

The incoming web URL is translated into a feed request:

| Web URL                                             | Feed request                                  |
| --------------------------------------------------- | --------------------------------------------- |
| `/realestate/forsale/tel-aviv-area`                 | `forsale/feed?region=3&page=1`                |
| `/realestate/forrent/tel-aviv-area`                 | `rent/feed?region=3&page=1`                   |
| `/realestate/forsale/tel-aviv-area?city=5000`       | `forsale/feed?region=3&city=5000&page=1`      |

If the page structure ever changes or the API is blocked, the parser fails
gracefully with a meaningful message and still writes valid (possibly empty)
output files.

## Architecture

Retrieval, processing and persistence are cleanly separated:

```
parser.py                    CLI entry point / orchestration only
yad2_parser/
├── config.py                endpoints, slug→region map, field config
├── models.py                Listing dataclass (the shared record)
├── fetcher.py     ── retrieval    URL → feed request → raw JSON (+ retries)
├── extractor.py   ── processing   raw JSON → list[Listing] (defensive)
└── persistence.py ── persistence  list[Listing] → JSON + CSV
tests/                       unit tests + fixtures (no network needed)
output/                      generated listings.json / listings.csv
```

### Extracted fields

`listing_id`, `price`, `city`, `street`, `rooms`, `area_sqm`, `floor`,
`property_type`, `url`, `image_url`.

Every field is optional — missing values become `null` (JSON) / empty (CSV),
so both files always contain the same records.

## Setup & usage

Requires **Python 3.11+**.

### Setup

Create an isolated virtual environment and install the dependencies:

```bash
# 1. Create & activate a virtual environment
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
```

> The project also ships a `.python-version` file, so if you use
> [pyenv](https://github.com/pyenv/pyenv) the correct interpreter (3.11.8) is
> selected automatically. When you are finished, run `deactivate` to leave the
> virtual environment.

### Run

```bash
python parser.py --url "https://www.yad2.co.il/realestate/forsale/tel-aviv-area"
```

Output is written to `output/listings.json` and `output/listings.csv`, and the
number of saved listings is printed to the console.

### Options

| Flag            | Default    | Description                                  |
| --------------- | ---------- | -------------------------------------------- |
| `--url`         | *required* | Yad2 listings page URL.                      |
| `--output-dir`  | `output`   | Where to write `listings.json` / `.csv`.     |
| `--limit`       | `20`       | Max number of listings to save.              |
| `--page`        | `1`        | Page number to retrieve.                     |
| `--verbose`     | off        | Enable debug logging.                        |

## Error handling

The parser handles the required failure modes gracefully — it never exits with
an unhandled exception:

- **Missing fields** in a listing → that field is `null`, the rest is kept.
- **Empty result pages** → empty (but valid) JSON/CSV, exit code `0`.
- **Network errors** → retried up to 3×, then a clear error message.
- **Structure changes / non-JSON / anti-bot pages** → detected and reported.

## Tests

```bash
pytest
```

The suite (network-free) covers the three required cases — a fully-populated
listing, a listing with missing fields, and an empty page — plus URL
translation, malformed payloads and value coercion.

## Notes & scope

Per the assignment, the following are intentionally **out of scope**: phone
numbers, multi-page crawling, price history, databases, dashboards, and
advanced anti-bot bypassing. Yad2 may change its API or tighten anti-bot
protection at any time; if that happens the parser degrades gracefully rather
than crashing.
