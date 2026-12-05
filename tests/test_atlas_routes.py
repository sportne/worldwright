import unittest

from worldwright.history import history_view, road_edge_spans, road_spans


def route(key, path, cost, boat=None, transfers=None):
    return {
        "id": key,
        "a": path[0],
        "b": path[-1],
        "path": path,
        "boat": boat or [],
        "transfers": transfers or [],
        "crossings": [],
        "cost": cost,
    }


class AtlasJourneyTests(unittest.TestCase):
    def test_freight_and_two_founding_journeys_keep_their_direction_cost_and_path(self):
        trade = route("0-5", [0, 1, 5], 21)
        first = route("founding-10-5-0", [5, 4, 0], 22)
        later = route("founding-20-0-5", [0, 2, 5], 24, [2], [[0, 2], [2, 5]])
        nearby_boat = route("founding-20-5-8", [5, 6, 8], 18, [6], [[5, 6], [6, 8]])
        record = {
            "routes": [trade],
            "sites": [
                {"id": 0, "founded": 10, "parent": 5, "kind": "open"},
                {"id": 5, "founded": 0, "parent": None, "kind": "open"},
                {"id": 8, "founded": 20, "parent": 5, "kind": "open"},
            ],
            "snapshots": [
                {"year": 10, "sites": [], "routes": [], "polities": []},
                {
                    "year": 20,
                    "sites": [],
                    "routes": [{"id": "0-5", "food": 6, "from": 5, "to": 0}],
                    "polities": [],
                },
            ],
            "events": [],
            "peoples": [],
            "founding_choice": {
                "expedition_routes": [later, nearby_boat, first],
                "decisions": [
                    {
                        "year": 10,
                        "departures": [
                            {
                                "sponsor": 5,
                                "destination": 0,
                                "route": first["id"],
                                "cost": 22,
                                "island": True,
                                "landmass": 2,
                            },
                        ],
                    },
                    {
                        "year": 20,
                        "departures": [
                            {
                                "sponsor": 0,
                                "destination": 5,
                                "route": later["id"],
                                "cost": 24,
                                "island": True,
                                "landmass": 2,
                            },
                            {
                                "sponsor": 5,
                                "destination": 8,
                                "route": nearby_boat["id"],
                                "cost": 18,
                                "island": False,
                                "landmass": 1,
                            },
                        ],
                    },
                ],
            },
        }

        view = history_view(record)
        island, _, mainland = view["sites"]
        self.assertTrue(island["island"])
        self.assertFalse(island["by_boat"])
        self.assertEqual(island["landmass"], 2)
        self.assertEqual(view["routes"][island["journey"]], first)
        self.assertFalse(mainland["island"])
        self.assertTrue(mainland["by_boat"])
        self.assertEqual(view["routes"][mainland["journey"]], nearby_boat)
        self.assertIn(later, view["routes"])
        self.assertEqual(view["active_routes"], [[], [0]])
        self.assertEqual(view["routes"][0], trade)


class RoadEdgeTests(unittest.TestCase):
    def test_links_require_walking_traffic_on_that_segment_and_observe_decay(self):
        roads = [
            route("busy", [0, 1, 5, 4], 4),
            route("boat", [4, 8, 9, 5], 4, [9], [[8, 9], [9, 5]]),
            route("light", [0, 4], 12),
        ]
        snapshots = []
        for year in range(10, 160, 10):
            flows = [{"id": "boat", "ore": 40}, {"id": "boat", "metal": 20}]
            if year <= 50:
                flows.extend([{"id": "busy", "food": 60}, {"id": "light", "food": 2}])
            snapshots.append({"year": year, "sites": [], "routes": flows, "polities": []})
        record = {"routes": roads, "snapshots": snapshots, "events": [], "sites": [], "peoples": []}
        expected = [[0, 1, 50, 150], [1, 5, 50, 150], [4, 5, 50, 150], [4, 8, 50, None]]
        self.assertEqual(road_edge_spans(record), expected)
        # Older schema-5 histories include road cells and trade traffic but no explicit links.
        record["roads"] = road_spans(record, 10)
        self.assertEqual(history_view(record)["road_edges"], expected)
