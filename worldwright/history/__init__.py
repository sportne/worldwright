"""Thousand-year settlement histories for a generated region."""

import gzip
import json

from .core import Terrain
from .founding import ChoiceHistory, charge
from .peoples import PeopleHistory
from .services import ServiceHistory
from .view import history_view

__all__ = [
    "ChoiceHistory",
    "PeopleHistory",
    "ServiceHistory",
    "Terrain",
    "charge",
    "history_view",
    "load_history",
    "regional_history",
    "save_history",
]


def regional_history(seed, layers, hydro):
    """Run the founding-choice history, with its peoples, on a region's resolved geography."""
    terrain = Terrain(seed, layers, hydro)
    record = PeopleHistory(terrain).run()
    record["geography"] = terrain.shared_record()
    return record


def save_history(path, record):
    text = json.dumps(record, allow_nan=False, separators=(",", ":"), default=_plain)
    # A fixed timestamp keeps the compressed file identical across repeat runs.
    with gzip.GzipFile(path, "wb", compresslevel=3, mtime=0) as target:
        target.write(text.encode("utf-8"))


def load_history(path):
    with gzip.open(path, "rt", encoding="utf-8") as source:
        return json.load(source)


def _plain(value):
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Unsupported JSON value: {type(value)}")
