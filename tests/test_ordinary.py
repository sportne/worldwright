import unittest

import numpy as np

from worldwright.ordinary import CELL_AREA, YEAR, natural_water, ocean_mask
from worldwright.rivers import ordinary_network


class OrdinaryWaterTests(unittest.TestCase):
    def setUp(self):
        self.terrain = np.array(
            [
                [-1] * 9,
                [-1, 9, 9, 9, 9, 9, 9, 9, -1],
                [-1, 9, 0, 2, 1, 4, 3, 2, -1],
                [-1, 9, 9, 9, 9, 9, 9, 9, -1],
                [-1] * 9,
            ],
            dtype=float,
        )
        self.ocean = ocean_mask(self.terrain)

    def bowls(self, volume):
        runoff = np.zeros_like(self.terrain)
        runoff[2, 2] = volume * CELL_AREA / YEAR
        return natural_water(self.terrain, self.ocean, runoff)

    def test_published_two_bowl_reference(self):
        for supply, left, right, export in [(2.5, 2, 1.5, 0), (6, 3, 3, 0), (10, 4, 4, 1)]:
            with self.subTest(supply=supply):
                water = self.bowls(supply)
                for col, stage in [(2, left), (4, right)]:
                    key = water["lake_id"][2, col]
                    self.assertAlmostEqual(water["lakes"][key]["level_m"], stage)
                self.assertAlmostEqual(
                    water["flow"][self.ocean.ravel()].sum() * YEAR / CELL_AREA, export
                )

    def test_inlet_spill_and_closed_terminal(self):
        self.terrain[0, 1:4] = 9  # Bound the donor on the north so it drains into the first pit.
        self.ocean = ocean_mask(self.terrain)
        runoff = np.zeros_like(self.terrain)
        runoff[1, 2] = 2.5 * CELL_AREA / YEAR
        water = natural_water(self.terrain, self.ocean, runoff)
        graph = ordinary_network(water, self.ocean, 1)
        nodes = {node["cell"]: node for node in graph["nodes"]}
        reaches = {r["id"]: r for r in graph["reaches"]}
        first, second = water["lake_id"][2, [2, 4]]
        self.assertTrue(nodes[first]["upstream"])
        outlet = reaches[nodes[first]["downstream"]]
        self.assertEqual(outlet["end"], second)
        self.assertAlmostEqual(outlet["flow_m3s"], 0.5 * CELL_AREA / YEAR)
        self.assertEqual(nodes[second]["terminal"], "lake")
        self.assertIsNone(nodes[second]["downstream"])

    def test_dry_and_exact_sill(self):
        self.assertFalse(self.bowls(0)["lakes"])
        water = self.bowls(2)
        self.assertEqual(len(water["lakes"]), 1)
        self.assertEqual(water["lakes"][20]["outlet_cells"], [])
        self.assertEqual(water["lakes"][20]["outflow_m3s"], 0)

    def test_inland_below_sea_is_not_ocean(self):
        self.terrain[2, 2] = -2
        self.assertFalse(ocean_mask(self.terrain)[2, 2])

    def test_flat_routes_to_exit(self):
        self.terrain[2, 2:7] = 3
        runoff = np.zeros_like(self.terrain)
        runoff[2, 2] = 1
        water = natural_water(self.terrain, self.ocean, runoff)
        self.assertFalse(water["lakes"])
        self.assertAlmostEqual(water["flow"][self.ocean.ravel()].sum(), 1)
