import unittest

import numpy as np

from worldwright.climate import MARSH, SWAMP, WATER, climate_settings, regional_climate, wetlands


class ClimateTests(unittest.TestCase):
    def test_reviewed_stream_and_forest_boundaries(self):
        settings = climate_settings(9001)
        self.assertAlmostEqual(settings["central_sea_level_c"], 14.036953788344235)
        self.assertAlmostEqual(settings["wind_angle_deg"], 222.06194843992796)
        settings["central_sea_level_c"] = 18
        z = np.zeros((1, 7))
        water = np.array([[False] * 6 + [True]])
        temperature, moisture, codes = regional_climate(
            settings, z, 650 * np.array([[0.59, 0.6, 0.8, 1.35, 2.0, 2.2, 2.0]]), water
        )
        np.testing.assert_array_equal(codes, [[5, 0, 1, 9, 10, 10, WATER]])
        self.assertTrue((temperature == 18).all())
        self.assertEqual(moisture[0, 4], 2)

    def test_wetland_forms_on_coastal_levels_and_fens_in_patches(self):
        # A 6 x 6 coast: the sea in column 0, low flat ground beside it, a dry plateau
        # beyond, and one filled hollow on the plateau.
        shape = (6, 6)
        z = np.full(shape, 80.0)
        z[:, 1:3] = 5.0
        ocean = np.zeros(shape, bool)
        ocean[:, 0] = True
        filled = z.copy()
        filled[4, 4] = 82.0
        fields = {
            "z": z,
            "q": np.zeros(shape),
            "lake_id": np.full(shape, -1),
            "water": ocean.copy(),
            "ocean": ocean,
            "temperature_c": np.full(shape, 10.0),
            "moisture_ratio": np.full(shape, 1.5),
            "grade": np.zeros(shape),
            "biome_id": np.full(shape, 2, np.uint8),
        }
        codes = wetlands(fields, {"lakes": []}, filled)
        # The coastal level is 12 cells of swamp under forest; the lone fen is too small.
        self.assertTrue((codes[:, 1:3] == SWAMP).all())
        self.assertEqual(codes[4, 4], 2)
        fields["biome_id"] = np.full(shape, 1, np.uint8)
        self.assertTrue((wetlands(fields, {"lakes": []}, filled)[:, 1:3] == MARSH).all())
