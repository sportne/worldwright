import unittest

import numpy as np

from worldwright.hydrology import drainage
from worldwright.rivers import river_network


class DrainageTests(unittest.TestCase):
    def test_bowl_drains_over_only_low_spill(self):
        z = np.full((7, 7), 9.0)
        z[2:5, 2:5] = 2
        z[1, 3], z[0, 3] = 5, 0
        land = z > 0
        area, basin, fill, receiver = drainage(z, land)
        np.testing.assert_array_equal(fill[2:5, 2:5], np.full((3, 3), 3))
        self.assertTrue((basin[2:5, 2:5] == basin[1, 3]).all())
        cell = 24
        visited = set()
        while land.flat[cell]:
            self.assertNotIn(cell, visited)
            visited.add(cell)
            cell = receiver.flat[cell]
        self.assertEqual(cell, 3)
        self.assertGreaterEqual(area.flat[cell], 10)

    def test_two_tributaries_share_one_outgoing_reach(self):
        down = np.arange(25, dtype=np.int32).reshape(5, 5)
        area = np.ones((5, 5), dtype=np.int32)
        land = np.ones((5, 5), dtype=bool)
        for cell, dest, count in [(6, 12, 2), (8, 12, 2), (12, 17, 5), (17, 22, 6)]:
            down.flat[cell], area.flat[cell] = dest, count
        land.flat[22] = False
        graph = river_network(land, down, area, 2)
        nodes = {node["cell"]: node for node in graph["nodes"]}
        self.assertEqual(nodes[12]["upstream"], ["R6", "R8"])
        self.assertEqual(nodes[12]["downstream"], "R12")
        self.assertEqual(nodes[17]["terminal"], "water")
        self.assertEqual([r["cells"] for r in graph["reaches"]], [[6, 12], [8, 12], [12, 17]])
        land.flat[22] = True
        area.flat[22] = 7
        graph = river_network(land, down, area, 2)
        self.assertEqual(graph["nodes"][-1]["terminal"], "frame")
        self.assertEqual(graph["reaches"][-1]["cells"], [12, 17, 22])
