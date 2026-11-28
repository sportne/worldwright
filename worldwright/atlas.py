"""Render a self-contained atlas exclusively from a saved region."""

import base64
import io
import json
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from .relief import terrain_image


def png(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def overlay(mask, color):
    pixels = np.zeros((*mask.shape, 4), dtype=np.uint8)
    pixels[mask] = color
    return png(Image.fromarray(pixels))


def pack(array, dtype):
    return base64.b64encode(array.astype(dtype).tobytes()).decode("ascii")


def render(region):
    manifest = json.loads((region / "world.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] not in (1, 2):
        raise ValueError("Unsupported saved region version")
    graph = json.loads((region / "rivers.json").read_text(encoding="utf-8"))
    with np.load(region / "layers.npz", allow_pickle=False) as layers:
        land = ~layers["ocean"] if "ocean" in layers else ~layers["water"]
        lake_ids = layers.get("lake_id")
        raw = layers["native_relief"]
        elev = layers["elevation_m"]
        fill = layers["drainage_elevation_m"] - elev
        basin = layers["basin"]
    base = terrain_image(raw.astype(float), land, manifest["sea_native"], np.zeros_like(raw))
    sizes = np.bincount(basin[land])
    major = land & (sizes[basin.clip(min=0)] >= 64)
    divide = np.zeros(land.shape, dtype=bool)
    divide[1:] |= major[1:] & major[:-1] & (basin[1:] != basin[:-1])
    divide[:, 1:] |= major[:, 1:] & major[:, :-1] & (basin[:, 1:] != basin[:, :-1])
    data = {
        "seed": manifest["seed"],
        "width": raw.shape[1],
        "height": raw.shape[0],
        "graph": graph,
        "base": png(base),
        "divides": overlay(divide, (89, 49, 88, 220)),
        "depressions": overlay(fill >= 1, (224, 115, 32, 185)),
        "deepest": int(fill.argmax()),
        "elevation": pack(elev, "<f4"),
        "fill": pack(fill, "<f4"),
    }
    if lake_ids is not None:
        data.update(
            lakeCells=pack(lake_ids, "<i4"), lakeImage=overlay(lake_ids >= 0, (39, 131, 157, 255))
        )
    template = Path(__file__).with_name("atlas.html").read_text(encoding="utf-8")
    payload = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    html = template.replace("/*REGION_DATA*/", payload)
    target = region / "atlas.html"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=region, suffix=".tmp", delete=False
    ) as temp:
        name = temp.name
        try:
            temp.write(html)
        except BaseException:
            temp.close()
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)
    return target
