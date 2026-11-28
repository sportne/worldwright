"""Routine and specialist services funded by local demand and bought from nearby places."""

from collections import defaultdict

from .core import CITY_HOUSEHOLDS, MIN_SHIPMENT, TOWN_HOUSEHOLDS, History, pair, route_id

ROUTINE_RATE = 0.54
SPECIALIST_RATE = 0.17
RESERVE_ACCESS = 0.20
SERVICE_RANGE = 45.0
SPECIALIST_MIN_HOUSEHOLDS = 18
MAX_SPECIALIST_SHARE = 0.32
MAX_UNFILLED_HIRING_SHARE = 0.12
SETUP_COST = 300.0
SETUP_SCALE = 0.68

SERVICE_FIELDS = {
    "service_funded_households": 0.0,
    "service_routine": 0.0,
    "service_routine_work": 0.0,
    "service_trade": 0.0,
    "service_trade_work": 0.0,
    "service_budget": 0.0,
    "service_ordered": 0.0,
    "service_purchased": 0.0,
    "service_unfilled": 0.0,
    "service_provider_limit": 0.0,
    "service_self": 0.0,
    "service_self_work": 0.0,
    "service_external": 0.0,
    "service_external_work": 0.0,
    "service_local": 0.0,
    "service_customers": [],
}


def size_rank(households):
    if households >= CITY_HOUSEHOLDS:
        return "city"
    if households >= TOWN_HOUSEHOLDS:
        return "town"
    return "village" if households > 0 else "unoccupied"


class ServiceHistory(History):
    def __init__(self, terrain, mode):
        super().__init__(terrain, "both")
        self.mode = mode
        self.service_routes_used = set()
        self.service_flows = []

    def assign_service_orders(self, active, rows, neighbors):
        remaining = {}
        limit = {}
        setup = {}
        for cell, site in active.items():
            row = rows[cell]
            net_food = row["food"] + row["imports"] - row["exports"]
            funded = min(site.households, max(0.0, net_food + RESERVE_ACCESS * site.stocks))
            routine = ROUTINE_RATE * funded
            # Keep the combined policy's freight-handling job allowance.
            trade = min(
                0.165 * (row["imports"] + row["exports"])
                + 0.13 * (row["metal_imports"] + row["metal_exports"]),
                0.26 * site.households,
            )
            routine_work = min(routine, row["labor"])
            trade_work = min(trade, row["labor"] - routine_work)
            spare = max(0.0, row["labor"] - routine_work - trade_work)
            remaining[cell] = SPECIALIST_RATE * funded
            limit[cell] = 0.0
            if site.households >= SPECIALIST_MIN_HOUSEHOLDS and not row["inundated"]:
                limit[cell] = min(
                    MAX_SPECIALIST_SHARE * site.households,
                    spare + MAX_UNFILLED_HIRING_SHARE * site.households,
                )
                setup[cell] = SETUP_COST / site.households**SETUP_SCALE
            row.update(
                SERVICE_FIELDS,
                local=routine,
                service_funded_households=funded,
                service_routine=routine,
                service_routine_work=routine_work,
                service_trade=trade,
                service_trade_work=trade_work,
                service_budget=remaining[cell],
                service_provider_limit=limit[cell],
            )

        options = [(penalty, provider, provider, 0.0) for provider, penalty in setup.items()]
        if self.mode == "new":
            options.extend(
                (cost + penalty, provider, buyer, cost)
                for provider, penalty in setup.items()
                for buyer, cost in neighbors[provider].items()
                if cost <= SERVICE_RANGE and remaining[buyer] > MIN_SHIPMENT
            )

        bookings = defaultdict(list)
        for _, provider, buyer, cost in sorted(options):
            quantity = min(limit[provider], remaining[buyer])
            if quantity <= MIN_SHIPMENT:
                continue
            bookings[provider].append((buyer, cost, quantity))
            limit[provider] -= quantity
            remaining[buyer] -= quantity
            rows[buyer]["service_ordered"] += quantity

        self.service_flows = []
        for provider, row in rows.items():
            orders = bookings[provider]
            booked = sum(quantity for _, _, quantity in orders)
            spare = row["labor"] - row["service_routine_work"] - row["service_trade_work"]
            fulfillment = min(1.0, spare / booked) if booked else 0.0
            customers = []
            for buyer, cost, quantity in orders:
                delivered = quantity * fulfillment
                rows[buyer]["service_purchased"] += delivered
                if provider == buyer:
                    row["service_self"] += quantity
                    row["service_self_work"] += delivered
                    continue
                row["service_external"] += quantity
                row["service_external_work"] += delivered
                customers.append(buyer)
                key = pair(provider, buyer)
                self.service_routes_used.add(key)
                self.service_flows.append(
                    {
                        "id": route_id(key),
                        "from": provider,
                        "to": buyer,
                        "cost": cost,
                        "ordered": quantity,
                        "amount": delivered,
                    }
                )
            row["service_customers"] = sorted(customers)
            row["service_local"] = row["service_routine"] + row["service_self"]
        for row in rows.values():
            row["service_unfilled"] = max(0.0, row["service_budget"] - row["service_purchased"])

    def population(self, active, rows, neighbors, changes):
        self.assign_service_orders(active, rows, neighbors)
        for row in rows.values():
            # The inherited population step adds freight services to this capacity
            # and limits assigned work to the remaining labor pool as before.
            row["local"] = row["service_local"] + row["service_external"]
        super().population(active, rows, neighbors, changes)
        for row in rows.values():
            row["local"] = row["service_local"]

    def capture(self, rows, flows, extracted, newly):
        super().capture(rows, flows, extracted, newly)
        snapshot = self.snapshots[-1]
        for row in snapshot["sites"]:
            for field, initial in SERVICE_FIELDS.items():
                row.setdefault(field, initial)
            row["size_rank"] = size_rank(row["households"])
        snapshot["service_flows"] = sorted(
            self.service_flows, key=lambda flow: (flow["from"], flow["to"])
        )
        for label, cutoff in (("town_size", TOWN_HOUSEHOLDS), ("city_size", CITY_HOUSEHOLDS)):
            snapshot["totals"][label] = sum(
                row["households"] >= cutoff for row in snapshot["sites"]
            )
        for label in (
            "service_budget",
            "service_ordered",
            "service_purchased",
            "service_external",
            "service_external_work",
        ):
            snapshot["totals"][label] = sum(row[label] for row in snapshot["sites"])

    def run(self):
        result = super().run()
        result["schema"] = 2
        result["service_policy"] = self.mode
        result["service_routes"] = [
            self.terrain.routes[key] for key in sorted(self.service_routes_used)
        ]
        return result
