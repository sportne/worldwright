"""Render a self-contained atlas exclusively from a saved region."""

import base64
import io
import json
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor

from .history import history_view, load_history
from .lore.first_hearth import first_hearth
from .lore.reader import LoreFile, statement_collection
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


def categorical_map(codes, colors):
    palette = np.zeros((256, 3), dtype=np.uint8)
    palette[: len(colors)] = [ImageColor.getrgb(color) for color in colors]
    return palette[codes]


def map_image(rgb, wet, ocean):
    rgb[wet] = (52, 119, 154)
    rgb[ocean] = (155, 194, 205)
    return png(Image.fromarray(rgb))


def climate_maps(settings, codes, ocean, temperature, moisture):
    wet = codes == settings["water_code"]
    families = settings["families"]
    biomes = settings["biomes"]

    def continuous(field, stops):
        colors = np.array([ImageColor.getrgb(color) for _, color in stops])
        levels = [value for value, _ in stops]
        return np.stack([np.interp(field, levels, ch) for ch in colors.T], axis=-1).astype(np.uint8)

    scales = {
        "temperature": [
            (-10, "#625b97"),
            (0, "#98bdd1"),
            (10, "#e6e5be"),
            (20, "#eac473"),
            (30, "#bb684b"),
        ],
        "moisture": [
            (0, "#a96442"),
            (0.8, "#dec181"),
            (1.35, "#d5dfb2"),
            (2, "#72ac9c"),
            (4, "#235a70"),
        ],
    }
    layers = {
        "detailed": categorical_map(codes, [b["color"] for b in biomes]),
        "grouped": categorical_map(codes, [families[b["family"]]["color"] for b in biomes]),
        "temperature": continuous(temperature, scales["temperature"]),
        "moisture": continuous(moisture, scales["moisture"]),
    }
    return {key: map_image(rgb, wet, ocean) for key, rgb in layers.items()}, scales


def lore_names(region, lore=None):
    """Place and people names from the region's lore file, if it has one: what each place name
    means, and the form an old name took when it was given; and the names of the rulers, houses
    and realms the lore tells of, by reign number, house number and capital."""
    names = {"places": {}, "peoples": {}, "meanings": {}, "formed": {}}
    names |= {"rulers": {}, "houses": {}, "realms": {}}
    if lore is None:
        if not (region / "lore.json.gz").is_file():
            return names
        lore = LoreFile(region)
    for slot in lore.data["slots"]:
        political = {"ruler_name": "ruler", "house_name": "house", "realm_name": "capital"}
        role = political.get(slot["kind"])
        if role:
            ident = slot["roles"][role].split(":")[1]
            key = {"ruler": "rulers", "house": "houses", "capital": "realms"}[role]
            names[key][int(ident.lstrip("rh"))] = slot["value"]
        kind = {"place_name": "place", "people_name": "people"}.get(slot["kind"])
        if kind:
            ident = int(slot["roles"][kind].split(":")[1])
            names[kind + "s"][ident] = slot["value"]
            words = slot["values"].get("meaning") or []
            if kind == "place" and any(words):
                names["meanings"][ident] = " ".join(w or "..." for w in words)
            formed = slot["values"].get("formed_as")
            if kind == "place" and formed not in (None, slot["value"]):
                names["formed"][ident] = [formed, slot["values"]["formed_in"]]
    return names


def map_layers(region, manifest, graph):
    """Encode the saved geography for the offline atlas, including optional geology layers."""
    with np.load(region / "layers.npz", allow_pickle=False) as layers:
        land = ~layers["ocean"]
        lake_ids = layers["lake_id"]
        settings = manifest["climate"]
        codes, temperature, moisture = (
            layers[k] for k in ("biome_id", "temperature_c", "moisture_ratio")
        )
        images, scales = climate_maps(settings, codes, ~land, temperature, moisture)
        geology = {}
        if "geology" in manifest:
            wet = layers["water"]
            for key in ("bedrock", "exposure"):
                field = layers[key + "_id"]
                legend = manifest["geology"][key]
                rgb = categorical_map(field, [item["color"] for item in legend])
                images[key] = map_image(rgb, wet, ~land)
                geology[key] = {
                    "codes": pack(field, "u1"),
                    "legend": legend,
                    "present": np.unique(field[~wet]).tolist(),
                }
        climate = {
            "settings": settings,
            "images": images,
            "scales": scales,
            "biome": pack(codes, "u1"),
            "temperature": pack(temperature, "<f4"),
            "moisture": pack(moisture, "<f4"),
            "rain": pack(layers["precipitation_mm_year"], "<f4"),
        }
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
    return {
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
        "climate": climate,
        "geology": geology,
        "lakeCells": pack(lake_ids, "<i4"),
        "lakeImage": overlay(lake_ids >= 0, (39, 131, 157, 255)),
    }


def render(region):
    manifest = json.loads((region / "world.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] != 5:
        raise ValueError("Render reads schema 5 regions. Older regions keep their saved atlas.")
    graph = json.loads((region / "rivers.json").read_text(encoding="utf-8"))
    data = map_layers(region, manifest, graph)
    history = load_history(region / "history.json.gz")
    data["living"] = history_view(history)
    lore = LoreFile(region) if (region / "lore.json.gz").is_file() else None
    data["names"] = lore_names(region, lore)
    data["statements"] = statement_collection(history, lore)
    data["book"] = first_hearth(history, lore)
    del history, lore
    template = Path(__file__).with_name("atlas.html").read_text(encoding="utf-8")
    map_ui = Path(__file__).with_name("atlas-map.js").read_text(encoding="utf-8")
    template = template.replace("/*MAP_UI*/\n", map_ui)
    history_ui = Path(__file__).with_name("atlas-history.js").read_text(encoding="utf-8")
    template = template.replace("/*SETTLEMENT_UI*/", history_ui)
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
