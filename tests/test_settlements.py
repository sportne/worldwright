import unittest

import numpy as np
from scipy.sparse import block_diag, csr_matrix
from scipy.sparse.csgraph import dijkstra

from worldwright.population import develop_population, food_trade
from worldwright.settlements import develop_mines, food_routes, promote_markets, settlement_history
from worldwright.travel import TrailNetwork, itinerary


def walking_graph(cell_count, edges):
    land = np.zeros((cell_count, cell_count))
    for a, b, cost in edges:
        land[a, b] = land[b, a] = cost
    land = csr_matrix(land)
    return block_diag((land, csr_matrix(land.shape), land), format="csr")


class SettlementHistoryTests(unittest.TestCase):
    def test_prior_trail_admits_later_food_route_and_shared_road_cost_waits_a_phase(self):
        graph = walking_graph(5, [(0, 1, 5), (1, 3, 96), (0, 4, 2)])
        network = TrailNetwork(graph)
        sites = [
            {"id": i, "cell": cell, "local": {"crop": crop, "graze": 0, "fish": 0}}
            for i, (cell, crop) in enumerate([(0, 20), (1, 0), (3, 0), (4, 20)], 1)
        ]
        self.assertEqual(food_routes(graph, {}, [sites[0], sites[2]], 3), [])
        network.finish_phase(2, food_routes(network.graph, {}, sites[:2], 2))
        first = network.routes[0]
        self.assertEqual(first["cost"], 5)
        self.assertEqual(network.graph[0, 1], 4)
        network.price_existing(3)
        latest = food_routes(network.graph, {}, [sites[0], sites[2]], 3)
        latest += food_routes(network.graph, {}, [sites[1], sites[3]], 3)
        self.assertEqual(
            [(r["cost"], r["path"]) for r in latest], [(100, [0, 1, 3]), (6, [1, 0, 4])]
        )
        network.finish_phase(3, latest)
        self.assertEqual(
            network.segments[0, 1], {"trail_phase": 2, "road_phase": 3, "journeys": [1, 2, 3]}
        )
        self.assertEqual(first["service_costs"], [{"phase": 2, "cost": 5}, {"phase": 3, "cost": 4}])
        self.assertEqual(network.graph[0, 1], 3)
        self.assertEqual(network.graph[11, 10], 3)
        self.assertEqual(graph[0, 1], 5)
        network.price_existing(4)
        self.assertEqual(first["service_costs"][-1], {"phase": 4, "cost": 3})
        self.assertEqual(first["path"], [0, 1])

    def test_three_opening_journeys_can_only_upgrade_an_earlier_trail(self):
        graph = walking_graph(4, [(0, 1, 1), (1, 2, 1), (2, 3, 1)])
        network = TrailNetwork(graph)
        latest = []
        for a, b in [(0, 2), (1, 2), (1, 3)]:
            costs, predecessors = dijkstra(network.graph, indices=a, return_predecessors=True)
            latest.append({"cost": float(costs[b]), **itinerary(a, b, predecessors, {}, 4)})
        network.finish_phase(2, latest)
        self.assertIsNone(network.segments[1, 2]["road_phase"])
        self.assertEqual(network.graph[1, 2], 0.8)
        network.finish_phase(3, [])
        self.assertEqual(network.segments[1, 2]["road_phase"], 3)
        self.assertEqual(network.graph[1, 2], 0.6)

    def test_boat_transfers_and_channel_crossings_keep_their_cost(self):
        n = 8
        graph = walking_graph(n, [(0, 1, 2), (4, 6, 6), (6, 7, 2)]).tolil()
        graph[1, n + 2] = graph[n + 3, 2 * n + 4] = 3
        graph[n + 2, n + 3] = 0.5
        graph = graph.tocsr()
        cost, predecessors = dijkstra(graph, indices=0, return_predecessors=True)
        destination = 2 * n + 7
        route = itinerary(0, destination, predecessors, {(4, 6): 5}, n)
        route["cost"] = float(cost[destination])
        network = TrailNetwork(graph)
        network.finish_phase(2, [route])
        self.assertEqual(route["path"], list(range(n)))
        self.assertEqual(route["boat"], [2, 3])
        self.assertEqual(route["crossings"], [5])
        self.assertEqual(list(network.segments), [(0, 1), (6, 7)])
        network.price_existing(3)
        self.assertAlmostEqual(route["service_costs"][-1]["cost"], route["cost"] - 0.8)
        for a, b in [(1, n + 2), (n + 2, n + 3), (n + 3, 2 * n + 4), (2 * n + 4, 2 * n + 6)]:
            self.assertEqual(network.graph[a, b], graph[a, b])

    def test_households_share_overlapping_catchment_production_when_neighbour_joins(self):
        shape = (11, 19)
        fields = {"water": np.zeros(shape, bool), "q": np.zeros(shape)}
        resources = {name: np.zeros(shape) for name in ("fish",)}
        resources.update({name: np.zeros(shape, bool) for name in ("crop", "graze", "timber")})
        resources["crop"][5, 9] = True
        resources["graze"][5, 9] = True
        a = {"id": 1, "cell": 5 * shape[1] + 5, "phase": 1}
        b = {"id": 2, "cell": a["cell"] + 8, "phase": 2}
        self.assertEqual(
            develop_population([a, b], [], [1, 2], fields, resources),
            [
                {"phase": 1, "shipments": []},
                {"phase": 2, "shipments": []},
            ],
        )
        self.assertEqual([h["phase"] for h in b["history"]], [2])
        earlier, later = a["history"]
        goods = "local_food_by_good_households"
        self.assertAlmostEqual(earlier[goods]["crop"], 1.6 * 2 / 3)
        self.assertAlmostEqual(earlier[goods]["graze"], 0.9 / 3)
        for good, total in earlier[goods].items():
            self.assertAlmostEqual(later[goods][good], total / 2)
            self.assertEqual(later[goods][good], b["history"][0][goods][good])

    def test_competing_food_routes_share_finite_surplus_and_create_wayside_work(self):
        sites = [{"id": i, "cell": cell} for i, cell in enumerate([0, 3, 4, 2, 1], 1)]
        routes = []
        for rid, destination, cost, path in [(1, 2, 60, [0, 1, 2, 3]), (2, 3, 90, [0, 4])]:
            routes.append(
                {
                    "id": rid,
                    "a": 1,
                    "b": destination,
                    "phase": 2,
                    "service_costs": [{"phase": 2, "cost": cost}],
                    "path": path,
                    "boat": [],
                    "crossings": [1] if rid == 1 else [],
                    "goods": [{"from": 1, "to": destination, "good": "crop"}],
                }
            )
        incoming, outgoing, opportunity, shipments = food_trade(sites, routes, {1: {"crop": 10}}, 2)
        self.assertAlmostEqual(outgoing[1], 3)
        self.assertAlmostEqual(sum(incoming.values()), 3)
        self.assertAlmostEqual(incoming[2], 1.8)
        self.assertAlmostEqual(incoming[3], 1.2)
        self.assertEqual(opportunity[4], {1: 0.3})
        self.assertEqual(opportunity[5], {})
        self.assertEqual([s["to"] for s in shipments], [2, 3])

    def test_mines_need_phase_demand_and_an_established_food_supplier(self):
        shape = (11, 48)
        size = np.prod(shape)
        start = shape[1] * 5 + 5
        fields = {k: np.zeros(shape) for k in ("q", "grade")}
        fields["water"] = np.zeros(shape, bool)
        resources = {k: np.zeros(shape, bool) for k in ("fresh", "crop", "graze", "fish", "timber")}
        sites = [{"id": 1, "cell": start}, {"id": 2, "cell": start + 38}]
        cells = np.arange(start, start + 38)
        graph = csr_matrix((np.ones(38), (cells, cells + 1)), shape=(3 * size, 3 * size))
        deposits = [
            {"mineral": "copper", "cell": start + 10},
            {"mineral": "bog iron", "cell": start + 25},
        ]
        routes = []
        partner = [{"goods": [{"from": 1, "to": 2, "good": "crop"}]}]

        def develop(phase, previous, network=graph):
            develop_mines(phase, deposits, sites, routes, previous, fields, resources, network, {})

        develop(2, partner)
        develop(3, [])
        develop(3, partner, csr_matrix(graph.shape))
        resources["crop"][:] = True
        develop(3, partner)
        self.assertEqual(len(sites), 2)
        resources["crop"][:] = False
        develop(3, partner)
        self.assertEqual(sites[-1]["mineral"], "copper")
        self.assertNotIn("site", deposits[1])
        self.assertEqual(routes[0]["path"], list(range(start, start + 11)))
        self.assertEqual(
            routes[0]["goods"],
            [{"from": 1, "to": 3, "good": "crop"}, {"from": 3, "to": 1, "good": "copper"}],
        )
        develop(4, partner)
        self.assertEqual([d["opened_phase"] for d in deposits], [3, 4])
        self.assertEqual([s["mineral"] for s in sites[2:]], ["copper", "bog iron"])

    def test_market_requires_different_partners_and_goods_and_opens_once(self):
        sites = [{"id": 1}]
        cargo = [{"from": 2, "to": 1, "good": "fish"}, {"from": 1, "to": 2, "good": "crop"}]
        events = []
        for phase in (3, 4):
            promote_markets(sites, [{"goods": cargo}], events, phase)
            if phase == 3:
                self.assertFalse(events)
                cargo.append({"from": 1, "to": 3, "good": "crop"})
        promote_markets(sites, [{"goods": cargo}], events, 4)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["reason"], [(2, "fish", 3, "crop")])
        self.assertEqual(events[0]["phase"], 4)

    def test_no_habitable_ground(self):
        shape = (12, 17)
        geography = {
            k: np.zeros(shape)
            for k in ("temperature_c", "moisture_ratio", "biome_id", "elevation_m")
        }
        geography.update(
            water=np.ones(shape, bool), ocean=np.ones(shape, bool), lake_id=np.full(shape, -1)
        )
        history = settlement_history(15, geography, {"lakes": [], "nodes": [], "reaches": []})
        self.assertEqual(len(history["phases"]), 4)
        for key in ("sites", "routes", "segments", "events", "deposits"):
            self.assertEqual(history[key], [])
