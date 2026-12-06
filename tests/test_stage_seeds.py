import unittest
from types import SimpleNamespace

from worldwright.history.rules import RNG_CHANNELS
from worldwright.history.terrain import Terrain, rng
from worldwright.region import STAGES, check_stage_seeds


class StageSeedTests(unittest.TestCase):
    def test_a_stage_seed_changes_only_its_own_stream(self):
        terrain = SimpleNamespace(seed=41, stage_seeds={"founders": 7})
        founders = Terrain.rng(terrain, "founders", 1).random(4)
        sites = Terrain.rng(terrain, "sites", 2).random(4)
        self.assertEqual(founders.tolist(), rng(7, "founders", 1).random(4).tolist())
        self.assertEqual(sites.tolist(), rng(41, "sites", 2).random(4).tolist())

    def test_sites_and_founders_keep_the_streams_saved_worlds_were_drawn_from(self):
        # Both were the "geography" channel, 2301, under keys 2 and 1.
        self.assertEqual(RNG_CHANNELS["sites"], 2301)
        self.assertEqual(RNG_CHANNELS["founders"], 2301)

    def test_every_history_stream_can_take_a_seed(self):
        self.assertTrue(set(RNG_CHANNELS) <= set(STAGES))

    def test_an_unknown_stage_is_refused(self):
        with self.assertRaisesRegex(ValueError, "unknown stage geography"):
            check_stage_seeds({"geography": 3})


if __name__ == "__main__":
    unittest.main()
