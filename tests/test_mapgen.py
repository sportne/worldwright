import hashlib
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from worldwright import mapgen


def small_mesh(spacing=50):
    inner, outer = mapgen.boundary_points(spacing * math.sqrt(2))
    points = mapgen.poisson_fill(inner, spacing, 6, mapgen.rand_float(3))
    return mapgen.Mesh(np.concatenate([outer, points]), len(outer), (len(inner), len(inner)))


class MapgenTests(unittest.TestCase):
    def test_constraints_include_last_row_and_column(self):
        constraints = np.array([[0, 2, 6], [10, 12, 16]])
        positions = np.array([[0.75, 0.5], [1, 1], [1.1, -0.2], [-0.2, 1.1]]) * mapgen.EXTENT
        np.testing.assert_allclose(
            mapgen.sample_constraints(positions, constraints), [9, 16, 6, 10]
        )

    def test_land_shape_matches_the_mapgen4_grid_for_seed_9001(self):
        # Checked against Mapgen4's own 128 x 128 constraint output for seed 9001.
        digest = hashlib.sha256(mapgen.land_shape(9001).tobytes()).hexdigest()
        self.assertEqual(digest, LAND_9001)

    def test_poisson_points_keep_their_spacing_and_fill_the_square(self):
        inner, _ = mapgen.boundary_points(40 * math.sqrt(2))
        points = mapgen.poisson_fill(inner, 40, 6, mapgen.rand_float(5))
        new = points[len(inner) :]
        distance, _ = cKDTree(points).query(new, k=2)
        self.assertGreaterEqual(distance[:, 1].min(), 40)
        grid = np.stack(np.meshgrid(np.arange(20, 1000, 40), np.arange(20, 1000, 40)), -1)
        gap, _ = cKDTree(points).query(grid.reshape(-1, 2))
        self.assertLess(gap.max(), 80)

    def test_rain_falls_on_the_windward_side_of_a_ridge(self):
        m = small_mesh()
        x = m.points[:, 0]
        ridge = np.clip(0.9 - abs(x - 500) / 150, 0.05, None).astype("f4")
        ridge[m.points[:, 0] < 150] = -0.2
        rain = mapgen.rainfall(m, ridge, wind_angle_deg=0)
        windward = (x > 380) & (x < 480)
        leeward = (x > 520) & (x < 620)
        self.assertGreater(rain[windward].mean(), 2 * rain[leeward].mean())

    def test_every_land_triangle_drains_to_the_sea_without_rising(self):
        m = small_mesh()
        cx = m.centroids[:, 0]
        elevation = np.where(cx < 300, -0.5, (cx - 300) / 700).astype("f4")
        rain = np.ones(len(m.points), dtype="f4")
        carved, receiver, channel = mapgen.drainage(m, elevation, rain)
        self.assertTrue((receiver[elevation >= 0] >= 0).all())
        self.assertTrue((carved <= elevation + 1e-7).all())
        self.assertTrue(channel[elevation > 0].all())
        for t in np.flatnonzero(elevation > 0)[:20]:
            seen = 0
            while elevation[t] >= -0.1 and seen < len(elevation):
                t, seen = receiver[t], seen + 1
            self.assertLess(elevation[t], -0.1)


LAND_9001 = "b3ea880ba5c5b6c3795deb3a511520e763de1a894f7f1221d071fcab73339959"

if __name__ == "__main__":
    unittest.main()


class MeshCacheTests(unittest.TestCase):
    def test_corrupt_archive_is_rebuilt_and_replaced(self):
        m = small_mesh(80)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / mapgen.MESH_CACHE
            m.save(path)
            path.write_bytes(path.read_bytes()[:100])
            with (
                patch.object(mapgen, "cache_dir", return_value=path.parent),
                patch.object(mapgen, "build_mesh", return_value=m) as build,
            ):
                self.assertIs(mapgen.mesh.__wrapped__(), m)
                np.testing.assert_array_equal(mapgen.mesh.__wrapped__().triangles, m.triangles)
                build.assert_called_once()

    def test_saved_mesh_loads_with_the_same_arrays(self):
        m = small_mesh(80)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mesh.npz"
            m.save(path)
            loaded = mapgen.Mesh.load(path)
        for name in mapgen.CACHED:
            np.testing.assert_array_equal(getattr(loaded, name), getattr(m, name))
        np.testing.assert_array_equal(loaded.locate(mapgen.RASTER), m.locate(mapgen.RASTER))
        np.testing.assert_array_equal(loaded.centroids, m.centroids)
