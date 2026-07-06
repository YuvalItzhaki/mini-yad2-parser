"""Mini Yad2 real-estate listings parser.

The package is split into three clearly separated layers:

* :mod:`yad2_parser.fetcher`     – data retrieval (network)
* :mod:`yad2_parser.extractor`   – data processing (raw JSON -> Listing)
* :mod:`yad2_parser.persistence` – data persistence (JSON / CSV)

:class:`yad2_parser.models.Listing` is the normalized record shared by all
layers.
"""

from .models import Listing

__all__ = ["Listing"]
__version__ = "1.0.0"
