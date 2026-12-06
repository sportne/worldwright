"""Decadal settlement histories for a generated region."""

import gzip
import json

from .conflict import ConflictHistory
from .disease import DiseaseHistory
from .founding import ChoiceHistory, charge
from .peoples import PeopleHistory
from .polities import PolityHistory
from .roads import road_edge_spans, road_spans
from .rules import LIVELIHOODS
from .services import ServiceHistory
from .terrain import Terrain
from .view import history_view

__all__ = [
    "ChoiceHistory",
    "ConflictHistory",
    "DiseaseHistory",
    "PeopleHistory",
    "PolityHistory",
    "ServiceHistory",
    "Terrain",
    "charge",
    "history_view",
    "load_history",
    "regional_history",
    "road_edge_spans",
    "road_spans",
    "save_history",
]


def regional_history(
    seed, layers, hydro, stage_seeds=None, livelihoods=LIVELIHOODS, geology_trial=None
):
    """Run the founding-choice history, with its peoples, raids, disease and polities, and
    record the roads its traffic wore."""
    terrain = Terrain(seed, layers, hydro, stage_seeds, livelihoods, geology_trial)
    record = PolityHistory(terrain).run()
    record["roads"] = road_spans(record, terrain.size)
    record["road_edges"] = road_edge_spans(record)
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
