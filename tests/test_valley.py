import unittest

import numpy as np

from worldwright.valley import protected_valley


class ValleyTests(unittest.TestCase):
    def test_protected_strip_and_unmodified_ridge(self):
        terrain = np.full((5, 31), 80.0)
        terrain[:, 27:] = 160
        cut = np.maximum(terrain - 40, 60)
        mask = np.zeros(terrain.shape, bool)
        mask[0] = True
        guide = np.arange(5) * 31 + 12
        result = protected_valley(terrain, cut, guide, mask, 39.0625)
        np.testing.assert_array_equal(result[1:, 10:15], cut[1:, 10:15])
        np.testing.assert_array_equal(result[:, 27:], terrain[:, 27:])
        np.testing.assert_array_equal(result[0], terrain[0])
        self.assertTrue(np.all((result[:, 20] >= cut[:, 20]) & (result[:, 20] <= terrain[:, 20])))
