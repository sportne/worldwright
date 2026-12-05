import unittest

import numpy as np

from worldwright.climate import (
    ACTS_AS,
    BIOMES,
    CLIMATES,
    MARSH,
    SWAMP,
    WATER,
    climate_settings,
    rain_factor,
    regional_climate,
    wetlands,
)
from worldwright.resources import food_resources


class ClimateTests(unittest.TestCase):
    def test_floodplain_requires_a_matching_nearby_stage(self):
        shape = (5, 17)
        z = np.full(shape, 50.0)
        # Separate alternative stages by three cells. Neither a stage far above
        # the ground nor two stages bracketing it make a match by themselves.
        z[:, 0] = 30
        z[:, 1] = 44
        z[:, 2] = 45
        z[:, 3] = 40
        z[:, 4] = 55
        z[:, 5] = 56
        z[:, 7] = 24
        q = np.zeros(shape)
        q[:, 0] = 1
        lake = np.full(shape, -1)
        lake[:, 3] = 3
        fields = {
            "z": z,
            "q": q,
            "lake_id": lake,
            "water": lake >= 0,
            "ocean": np.zeros(shape, bool),
            "temperature_c": np.ones(shape),
            "moisture_ratio": np.full(shape, 1.5),
            "grade": np.zeros(shape),
            "biome_id": np.ones(shape, np.uint8),
        }
        codes = wetlands(fields, {"lakes": [{"cell": 3, "level_m": 50}]}, z)
        # The lake's surface is at 50 even though its bed is at 40. Columns at
        # +/-5 m qualify, and the lake's influence ends five cells away.
        for col in (2, 4, 6, 8):
            self.assertTrue((codes[:, col] == MARSH).all(), col)
        for col in (0, 1, 3, 5, 7, 9, 16):
            self.assertTrue((codes[:, col] == 1).all(), col)

    def test_reviewed_stream_and_forest_boundaries(self):
        settings = climate_settings(9001, "temperate")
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


class WideClimateTests(unittest.TestCase):
    def test_each_climate_is_equally_likely(self):
        kinds = [climate_settings(seed)["kind"] for seed in range(400)]
        for kind in CLIMATES:
            self.assertTrue(70 <= kinds.count(kind) <= 130, (kind, kinds.count(kind)))
        # The seed's draws of central temperature and wind are unchanged by its climate.
        cold = climate_settings(9001, "cold")
        self.assertAlmostEqual(cold["wind_angle_deg"], 222.06194843992796)

    def test_rain_changes_from_the_temperate_edge(self):
        self.assertEqual(rain_factor(climate_settings(1, "temperate"), 5).tolist(), [1] * 5)
        arid = rain_factor(climate_settings(1, "arid"), 5)
        self.assertAlmostEqual(arid[0], 1)
        self.assertAlmostEqual(arid[-1], 0.2)
        cold = rain_factor(climate_settings(1, "cold"), 5)
        self.assertAlmostEqual(cold[0], 0.5)
        self.assertAlmostEqual(cold[-1], 1)

    def test_temperate_land_in_a_wide_climate_is_classed_as_the_preset_classes_it(self):
        z = np.zeros((1, 5))
        water = np.zeros((1, 5), bool)
        rain = 650 * np.array([[0.59, 0.7, 1.0, 1.5, 2.2]])
        settings = climate_settings(1, "arid")
        settings["central_sea_level_c"] = 10
        _, _, wide = regional_climate(settings, z, rain, water)
        settings["kind"] = "temperate"
        _, _, preset = regional_climate(settings, z, rain, water)
        np.testing.assert_array_equal(wide, preset)

    def test_heat_raises_moisture_demand_and_cold_land_turns_to_tundra(self):
        settings = climate_settings(1, "arid")
        settings["central_sea_level_c"] = 28
        z = np.zeros((1, 3))
        _, moisture, codes = regional_climate(
            settings, z, np.array([[200.0, 900.0, 2500.0]]), np.zeros((1, 3), bool)
        )
        # 28 °C asks 650 + 10 * 58.93 mm.
        self.assertAlmostEqual(moisture[0, 1], 900 / 1239.3)
        np.testing.assert_array_equal(codes, [[13, 15, 17]])
        cold = climate_settings(1, "cold")
        _, _, codes = regional_climate(
            cold, np.zeros((101, 1)), np.full((101, 1), 400.0), np.zeros((101, 1), bool)
        )
        # Polar desert at the north edge (-20 °C), then tundra and taiga, and dry steppe at 12 °C.
        self.assertEqual((codes[0, 0], codes[12, 0], codes[30, 0], codes[100, 0]), (20, 19, 18, 0))

    def test_newer_biomes_act_as_reviewed_ones(self):
        self.assertEqual(ACTS_AS[18], 3)
        self.assertEqual(len(BIOMES), 21)
        shape = (4, 4)
        fields = {
            "z": np.full(shape, 5.0),
            "q": np.zeros(shape),
            "lake_id": np.full(shape, -1),
            "water": np.zeros(shape, bool),
            "ocean": np.zeros(shape, bool),
            "temperature_c": np.full(shape, 1.0),
            "moisture_ratio": np.full(shape, 1.5),
            "grade": np.zeros(shape),
            "biome_id": np.full(shape, 18, np.uint8),
        }
        # Wet taiga becomes swamp, as cool upland forest does.
        self.assertTrue((wetlands(fields, {"lakes": []}, fields["z"]) == SWAMP).all())


class LivelihoodTests(unittest.TestCase):
    def fields(self, biome, temperature, moisture):
        shape = (1, 6)
        q = np.zeros(shape)
        q[0, 0] = 5.0
        return {
            "z": np.full(shape, 50.0),
            "q": q,
            "lake_id": np.full(shape, -1),
            "water": np.zeros(shape, bool),
            "ocean": np.zeros(shape, bool),
            "sizes": np.zeros(1),
            "temperature_c": np.full(shape, temperature),
            "moisture_ratio": np.full(shape, moisture),
            "grade": np.zeros(shape),
            "biome_id": np.full(shape, biome, np.uint8),
        }

    def test_desert_beside_a_river_is_farmed_and_dry_pasture_grazed_by_its_moisture(self):
        res = food_resources(self.fields(13, 25.0, 0.2), {"nodes": [], "lakes": []})
        # The river is in column 0; columns 1 is within 1 km of it.
        self.assertEqual(res["crop"][0].tolist(), [False, True, False, False, False, False])
        self.assertTrue(res["graze"][0, 2:].all())
        self.assertAlmostEqual(res["graze_value"][0, 3], 0.32 * 0.2 / 0.5)
        self.assertFalse(res["range"].any())

    def test_flat_rainforest_is_wooded_swidden_cropland(self):
        res = food_resources(self.fields(17, 25.0, 2.5), {"nodes": [], "lakes": []})
        self.assertEqual(res["swidden"][0].tolist(), [False] + [True] * 5)
        self.assertTrue((res["crop"] == res["swidden"]).all())
        self.assertTrue(res["timber"][0, 1:].all())
        steep = self.fields(17, 25.0, 2.5)
        steep["grade"][:] = 0.1
        self.assertFalse(food_resources(steep, {"nodes": [], "lakes": []})["crop"].any())

    def test_cold_forest_is_range_for_herding_and_hunting(self):
        res = food_resources(self.fields(18, -3.0, 1.0), {"nodes": [], "lakes": []})
        self.assertTrue(res["range"][0, 1:].all())
        self.assertFalse(res["graze"].any() or res["crop"].any())
