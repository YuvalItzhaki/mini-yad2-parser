"""Static configuration: endpoints and the mapping between the human-facing
Yad2 URL and the gateway feed API used for retrieval."""

from __future__ import annotations

# The public Yad2 pages (e.g. https://www.yad2.co.il/realestate/forsale/...)
# are protected by a Radware anti-bot loader, so scraping the rendered HTML is
# unreliable.  The same data, however, is served as clean JSON by the site's
# own gateway API, which is what the front-end itself consumes.
GATEWAY_BASE = "https://gw.yad2.co.il/realestate-feed"

# Base URL used to build a canonical listing link from its token.
ITEM_URL_TEMPLATE = "https://www.yad2.co.il/realestate/item/{token}"

# The web path uses "forsale"/"forrent"; the gateway uses "forsale"/"rent".
CATEGORY_TO_FEED = {
    "forsale": "forsale",
    "forrent": "rent",
    "rent": "rent",
    "commercial": "commercial",
}

# Yad2 area slugs -> gateway ``region`` id.  The region id is *required* by the
# feed API.  These ids were confirmed against the live API; "tel-aviv-area" is
# the slug used in the assignment example.
SLUG_TO_REGION = {
    "tel-aviv-area": 3,
    "center-area": 1,
    "hamerkaz-area": 1,
    "sharon-area": 1,
    "south-area": 2,
    "hadarom-area": 2,
    "hashfela-area": 5,
    "north-area": 7,
    "hatzafon-area": 7,
    "jerusalem-area": 6,
    "judea-samaria-area": 4,
}

# Region id used when a slug cannot be resolved, so the parser still produces
# output instead of failing.  A warning is emitted when this fallback is used.
DEFAULT_REGION = 3

# Query parameters we are confident the feed API accepts.  Anything else in the
# incoming URL is ignored to avoid the API rejecting the whole request.
ALLOWED_FEED_PARAMS = {
    "region",
    "city",
    "neighborhood",
    "page",
    "minPrice",
    "maxPrice",
    "minRooms",
    "maxRooms",
}

# Feed response buckets that contain regular real-estate listings, in priority
# order.  "yad1" is a separate product and is intentionally excluded.
LISTING_BUCKETS = ("platinum", "private", "agency")

DEFAULT_LIMIT = 20
