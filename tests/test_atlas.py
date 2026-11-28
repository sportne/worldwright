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
