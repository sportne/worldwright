"""Regional settlement rules and the stable random stream identifiers used by saved worlds."""

GEOGRAPHY_LAYERS = (
    "elevation_m",
    "water",
    "ocean",
    "lake_id",
    "biome_id",
    "temperature_c",
    "moisture_ratio",
)
YEARS = range(0, 1501, 10)
TILE = 8
RADIUS = 7
# A place herds and hunts over range within this many km, farther than it farms or grazes.
RANGE_KM = 20
START_FIELDS = 3
ROUTE_LIMIT = 90
MIN_DISTANCE = 6
FOUNDER_DISTANCE = 68
COHORT = 8
FOUNDING_INTERVAL = 30
MIN_VIABLE_HOUSEHOLDS = 7
FOOD_PER_FIELD = 13
MIN_SHIPMENT = 0.025
TOWN_HOUSEHOLDS = 125
# Each decade's census records these food and trade accounts for every place.
CENSUS = ("crop", "grazing", "fishing", "imports", "exports")
CITY_HOUSEHOLDS = 500
# Provisions and workers to clear one wooded field.
CLEAR_WOODLAND, CLEAR_WOODLAND_WORK = 4.1, 3.8
WELL_COST = 2 * CLEAR_WOODLAND
# A tile with no site may hold a marginal site, which only refugees settle: ground up to
# this grade, marsh and swamp allowed, with this much starter food.
MARGINAL_GRADE, MARGINAL_FOOD = 0.15, 8
WELL_HOUSEHOLDS = 30
# Stores beyond this much food per household spoil.
STORE_CAP = 0.64
# Each decade bog iron regrows this share of its stock. A worked-out copper deposit is
# followed deeper once, gaining DEEP_STOCK times its stock at DEEP_YIELD of its output per
# worker. A hidden deposit within reach of a place is found with PROSPECT_CHANCE a decade.
BOG_REGROWTH, DEEP_STOCK, DEEP_YIELD, PROSPECT_CHANCE = 0.05, 2.0, 0.5, 0.05
# Livelihoods of generator 16, each of which can be switched off for a trial (design 53).
LIVELIHOODS = ("wild", "salt")
# Wild food: woodland at WILD_MIN_C or warmer, not claimed as a field, feeds WILD_FOOD a km²
# of game and wild plants within RANGE_KM, and land beside the sea SHORE_FOOD a cell of
# shellfish, seabirds and strand within RADIUS. Both are commons, like pasture and fish.
WILD_FOOD, SHORE_FOOD, WILD_MIN_C = 0.03, 0.05, 2
# Salt sources, with the work and fuel to make a unit of salt at each kind.
SALT_KINDS = {
    "solar pan": (0.5, 0.0),
    "boiled pan": (0.8, 1.0),
    "salt lake": (0.5, 0.0),
    "brine spring": (0.6, 0.6),
    "solar brine spring": (0.6, 0.0),
}
# A sea pan is solar, and a brine spring is evaporated in the sun, at SOLAR_C or warmer with
# moisture up to SOLAR_MOISTURE. A closed lake of SALT_LAKE_KM2 or more is a salt lake where
# moisture is below SALT_LAKE_MOISTURE.
SOLAR_C, SOLAR_MOISTURE, SALT_LAKE_KM2, SALT_LAKE_MOISTURE = 15, 1.0, 4, 0.85
PAN_GRADE, PAN_HEIGHT = 0.02, 10
# Brine springs: one try per BRINE_BLOCK km block, on dry ground within BRINE_HEIGHT, up to
# BRINE_GRADE and more than BRINE_SEA km from the sea.
BRINE_BLOCK, BRINE_CHANCE, BRINE_HEIGHT, BRINE_GRADE, BRINE_SEA = 32, 0.15, (20, 400), 0.05, 16
# A source is worked by the nearest place of SALT_HOUSEHOLDS or more within SALT_REACH km on
# its landmass. Each decade a place wants salt per household, per unit of grazing food and per
# unit of fishing and hunting food, and a place making SALT_WORKS a decade has salt works.
SALT_REACH, SALT_HOUSEHOLDS, SALT_WORKS = 7, 10, 0.5
SALT_PER_HOUSEHOLD, SALT_PER_HERD, SALT_PER_CATCH = 0.01, 0.01, 0.01
# Salt goes at most SALT_LEGS links from its maker, stopping between only at market towns.
SALT_LEGS = 4
# Each named stream can take its own seed (see Terrain.rng). Sites and founders share a
# channel under different keys, as they did when both were "geography".
RNG_CHANNELS = {
    "weather": 617,
    "sites": 2301,
    "founders": 2301,
    "founding": 2303,
    "stock": 2309,
    "drift": 2311,
    "explore": 2313,
    "scout": 2317,
    "raid": 2333,
    "disease": 2339,
    "polity": 2341,
    "prospect": 2347,
    "disease_kind": 2351,
    "revenge": 2357,
    "salt": 2371,
}
