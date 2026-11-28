import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from worldwright.atlas import render


class AtlasTests(unittest.TestCase):
    def test_legacy_region_preserves_text_in_inline_json(self):
        with tempfile.TemporaryDirectory() as folder:
            region = Path(folder)
            manifest = {"schema_version": 1, "seed": 41, "sea_native": 0}
            graph = {"nodes": [], "reaches": [], "label": "elevation < 10 m"}
            (region / "world.json").write_text(json.dumps(manifest), encoding="utf-8")
            (region / "rivers.json").write_text(json.dumps(graph), encoding="utf-8")
            z = np.arange(9).reshape(3, 3)
            np.savez(
                region / "layers.npz",
                water=z == 0,
                native_relief=z,
                elevation_m=z,
                drainage_elevation_m=z,
                basin=np.zeros_like(z),
            )
            html = render(region).read_text(encoding="utf-8")

        encoded = html.split("const data = ", 1)[1]
        data, end = json.JSONDecoder().raw_decode(encoded)
        self.assertNotIn("<", encoded[:end])
        self.assertEqual(data["graph"], graph)
        self.assertNotIn("lakeCells", data)

    def test_settlement_history_renders_from_both_saved_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            region = Path(folder)
            manifest = {
                "schema_version": 4,
                "seed": 42,
                "sea_native": 0,
                "climate": {
                    "water_code": 0,
                    "families": [{"label": "Land", "color": "#345678"}],
                    "biomes": [{"label": "Land", "family": 0, "color": "#123456"}],
                },
            }
            (region / "world.json").write_text(json.dumps(manifest), encoding="utf-8")
            (region / "rivers.json").write_text('{"nodes":[],"reaches":[]}', encoding="utf-8")
            z = np.arange(9).reshape(3, 3)
            zeros = np.zeros_like(z)
            np.savez(
                region / "layers.npz",
                ocean=z == 0,
                native_relief=z,
                elevation_m=z,
                drainage_elevation_m=z,
                basin=zeros,
                biome_id=zeros,
                temperature_c=zeros,
                moisture_ratio=zeros,
                precipitation_mm_year=zeros,
            )
            base_history = {
                "version": 1,
                "phases": [{"id": 1, "name": "Founding", "minerals": []}],
                "sites": [],
                "routes": [],
                "events": [],
                "deposits": [],
            }
            for history in (
                base_history,
                {
                    **base_history,
                    "version": 2,
                    "stages": [{"name": "hamlet", "min_households": 0}],
                    "segments": [],
                    "food_flows": [{"phase": 1, "shipments": []}],
                },
            ):
                with self.subTest(version=history["version"]):
                    (region / "settlements.json").write_text(json.dumps(history), encoding="utf-8")
                    html = render(region).read_text(encoding="utf-8")
                    data, _ = json.JSONDecoder().raw_decode(html.split("const data = ", 1)[1])
                    self.assertEqual(data["history"], history)
                    self.assertIn("function initHistory()", html)
