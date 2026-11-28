import unittest

import numpy as np

from worldwright.climate import WATER, climate_settings, regional_climate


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
