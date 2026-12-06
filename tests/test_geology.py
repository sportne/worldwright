import unittest
from collections import defaultdict
from types import SimpleNamespace

import numpy as np

from worldwright.geology import BEDROCK, SUBMERGED, bedrock, surface_exposure
from worldwright.history.core import History


class GeologyTests(unittest.TestCase):
    def test_bedrock_repeats_and_can_be_redrawn_on_one_landscape(self):
        elevation = np.zeros((80, 120), dtype=np.float32)
        rock = bedrock(41, elevation)
        np.testing.assert_array_equal(rock, bedrock(41, elevation))
        self.assertEqual(rock.shape, elevation.shape)
        self.assertTrue((rock < len(BEDROCK)).all())
        self.assertTrue((rock != bedrock(42, elevation)).any())

    def test_channels_cover_rock_and_water_has_its_own_code(self):
        z = np.zeros((8, 9))
        wet = np.zeros_like(z, dtype=bool)
        wet[0, 0] = True
        grade = np.zeros_like(z)
        grade[4, 4:6] = 0.08
        fields = {"z": z, "grade": grade, "water": wet}
        empty = surface_exposure(fields, {"reaches": []})
        self.assertEqual(empty[0, 0], SUBMERGED)
        self.assertEqual(empty[0, 1], 0)
        self.assertEqual(empty[4, 4], 2)
        channel = surface_exposure(fields, {"reaches": [{"cells": [40]}]})
        self.assertEqual(channel[4, 4], 1)
        self.assertEqual(channel[4, 5], 2)
        self.assertEqual(channel[4, 3], 1)

    def test_a_quern_sale_accounts_for_both_cargoes_and_only_uses_an_existing_link(self):
        history = History.__new__(History)
        history.terrain = SimpleNamespace(quarry_near={7: [(2, 10)]})
        history.service_pairs = lambda: {(10, 20)}
        active = {c: SimpleNamespace(households=20, fields=[1, 2, 3, 4]) for c in (10, 20, 30)}
        rows = {
            c: {
                "labor": 10.0,
                "hauling": 0.0,
                "imports": 0.0,
                "exports": 0.0,
                "food": 35,
                "crop": 10,
            }
            for c in active
        }
        capacity = {(10, 20): 1.5, (10, 30): 9.0}
        neighbors = {10: {20: 8.0, 30: 2.0}, 20: {10: 8.0}, 30: {10: 2.0}}
        flows = defaultdict(lambda: defaultdict(float))
        worked = history.quarry_trade(active, rows, neighbors, capacity, flows, defaultdict(dict))
        self.assertEqual(worked, {7: (10, 1.75)})
        self.assertEqual(capacity[10, 20], 0)
        self.assertEqual(dict(flows), {(10, 20): {"querns": 0.75}, (20, 10): {"food": 0.75}})
        self.assertEqual(rows[20]["exports"], rows[10]["imports"])
        self.assertNotIn("querns_used", rows[30])
