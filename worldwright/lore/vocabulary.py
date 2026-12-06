"""Typed references, role declarations and glosses for the saved lore document."""

from . import myth
from .modules import ALWAYS, MODULES
from .names import MEANINGS

REFERENCES = {
    "place": {"in": "history", "table": "sites", "key": "id", "id": "int"},
    "event": {"in": "history", "table": "events", "key": "id", "id": "str"},
    "people": {"in": "history", "table": "peoples", "key": "id", "id": "int"},
    "shock": {"in": "history", "table": "geography.shocks", "key": "id", "id": "str"},
    "deposit": {"in": "history", "table": "geography.deposits", "key": "cell", "id": "int"},
    "ruler": {"in": "lore", "table": "rulers", "key": "id", "id": "str"},
    "house": {"in": "lore", "table": "houses", "key": "id", "id": "str"},
    "situation": {"in": "lore", "table": "situations", "key": "id", "id": "str"},
    "figure": {"in": "lore", "table": "figures", "key": "id", "id": "str"},
    "entity": {"in": "lore", "table": "entities", "key": "id", "id": "str"},
    "custom": {"in": "lore", "table": "customs", "key": "id", "id": "str"},
    "claim": {"in": "lore", "table": "claims", "key": "id", "id": "str"},
    "slot": {"in": "lore", "table": "slots", "key": "id", "id": "str"},
    "myth": {"in": "lore", "table": "myths", "key": "id", "id": "str"},
}

# Vocabulary. Roles map to a reference kind: "place", "place?" (may be empty) or "[place]" (a list).
# Values map to a literal type. Situations keep their participants in roles and other references
# in links. Glosses are authored text with {role} and {value} placeholders.


def kind(gloss, roles=None, values=None, links=None, holy=False, judged=None):
    out = {"gloss": gloss, "roles": roles or {}, "values": values or {}}
    if links is not None:
        out["links"] = links
    if holy:
        out["holy"] = True
    if judged is not None:
        out["judged"] = judged
    return out


EV = {"events": "[event]"}
SITUATIONS = {
    "refuge_origin": kind(
        "{raider} raided {home} in {year} ({outcome}), and its people founded {refuge}",
        {
            "raider": "place",
            "home": "place",
            "refuge": "place",
            "raider_people": "people?",
            "home_people": "people?",
            "refuge_people": "people?",
        },
        {"year": "int", "outcome": "str", "revenge": "bool", "marginal": "bool"},
        EV,
    ),
    "feud_chain": kind(
        "a feud among {places}, begun when {first_raider} raided {first_target} in {year}",
        {
            "places": "[place]",
            "first_raider": "place",
            "first_target": "place",
            "first_raider_people": "people?",
            "first_target_people": "people?",
            "holder": "place?",
            "payer": "place?",
        },
        {"year": "int", "paid": "float"},
        EV | {"settled": "event?"},
    ),
    "former_mining_village": kind(
        "{place} lived by mining from {mined_from} to {mined_until}",
        {"place": "place", "people": "people?"},
        {"year": "int", "mined_from": "int", "mined_until": "int"},
        EV,
    ),
    "declining_town": kind(
        "{place} had {peak} households in {peak_year} and has {now} now",
        {"place": "place", "people": "people?"},
        {"year": "int", "peak": "float", "peak_year": "int", "now": "float", "held_market": "bool"},
        EV,
    ),
    "founding_lineage": kind(
        "{mother} founded {daughters} that still live",
        {"mother": "place", "daughters": "[place]", "people": "people?"},
        {"year": "int"},
        EV,
    ),
    "great_dying": kind(
        "{place} lost {share} of its households to disease in {year}",
        {"place": "place", "people": "people?"},
        {"year": "int", "share": "float"},
        EV,
    ),
    "hunger_years": kind(
        "{place} lost {share} of its households to hunger in {year}",
        {"place": "place", "people": "people?"},
        {"year": "int", "share": "float"},
        EV,
    ),
    "lost_village": kind(
        "{village}, abandoned in {year}, is remembered at {carrier}",
        {"village": "place", "carrier": "place", "people": "people?"},
        {"year": "int", "peak": "float"},
        EV,
    ),
    "ore_finding": kind(
        "{finder} found {mineral} at {deposit} in {year}",
        {"finder": "place", "deposit": "deposit", "people": "people?"},
        {"year": "int", "mineral": "str"},
        EV,
    ),
    "regional_famine": kind(
        "{name}, from {decades}, struck {struck}, worst at {worst}; {deaths} households died "
        "and {haven} took in the hungry",
        {
            "shocks": "[shock]",
            "struck": "[place]",
            "worst": "place",
            "haven": "place?",
            "peoples": "[people?]",
        },
        {
            "year": "int",
            "decades": "[int]",
            "span": "int",
            "deaths": "float",
            "dying_places": "int",
            "fled": "float",
            "haven_households": "float",
        },
        EV | {"haven_events": "[event]", "name": "slot"},
    ),
    "royal_house": kind(
        "{house} has reigned at {seat} since {year}, {reigns} reigns",
        {
            "house": "house",
            "seat": "place",
            "people": "people?",
            "rulers": "[ruler]",
            "founder": "ruler",
            "reigning": "ruler",
        },
        {"year": "int", "reigns": "int", "contested": "int", "restored": "bool"},
        EV,
    ),
    "conquest": kind(
        "{conqueror} took the realm of {conquered}, {places} places, in {year}, the last battle "
        "at {battle}",
        {
            "conqueror": "place",
            "conquered": "place",
            "battle": "place",
            "conqueror_people": "people?",
            "conquered_people": "people?",
            "conqueror_ruler": "ruler?",
            "conquered_ruler": "ruler?",
        },
        {"year": "int", "places": "int", "lone": "bool", "kept": "bool"},
        EV,
    ),
    "liberation": kind(
        "{rebel} threw off {overlord}, which had taken it in {taken_in}, in {year}",
        {
            "rebel": "place",
            "overlord": "place",
            "rebel_people": "people?",
            "overlord_people": "people?",
            "liberator": "ruler?",
        },
        {"year": "int", "places": "int", "taken_in": "int", "restored": "bool"},
        EV,
    ),
    "fallen_seat": kind(
        "{place} headed a realm of {peak} places in {year} and heads none now",
        {"place": "place", "people": "people?", "last": "ruler"},
        {"year": "int", "peak": "int", "ended": "str?"},
        EV,
    ),
    "broken_realm": kind(
        "{breakaways} broke away from {realm} when {dead} died in {year}",
        {
            "realm": "place",
            "breakaways": "[place]",
            "people": "people?",
            "dead": "ruler",
            "heir": "ruler?",
        },
        {"year": "int", "places": "int"},
        EV,
    ),
}
AT = {"place": "place"}
ENTITIES = {
    "trail": kind("a trail of flight at {place} from {ends}", AT | {"ends": "[place]"}),
    "hearthstone": kind(
        "a hearthstone at {place}, carried from {origin}", AT | {"origin": "place"}
    ),
    "treaty_stone": kind(
        "a treaty stone at {place}, set by {figures}",
        AT | {"about": "[event]", "figures": "[figure]"},
    ),
    "old_workings": kind("old workings near {place}, at {cell}", AT | {"cell": "deposit"}),
    "slag_heaps": kind("slag heaps at {place}", AT),
    "market_square": kind("an empty market square at {place}", AT),
    "ruined_quarters": kind("ruined quarters at {place}", AT),
    "founders_cairn": kind(
        "a founder's cairn at {place} for {figures}", AT | {"figures": "[figure]"}
    ),
    "plague_pit": kind("a plague pit at {place}", AT | {"about": "[event]"}),
    "boundary_stone": kind(
        "a boundary stone at {place} where goods were left in the sickness",
        AT | {"about": "[event]"},
    ),
    "hunger_stone": kind("a hunger stone at {place}", AT | {"about": "[event]"}),
    "ruins": kind("ruins at {place}", AT | {"about": "[event]"}),
    "famine_graves": kind("famine graves at {place}", AT | {"about": "[event]"}),
    "memorial_stone": kind("a famine memorial at {place} for {years}", AT, {"years": "[int]"}),
    "royal_barrows": kind(
        "the barrows of {house} at {place}, a holy place", AT | {"house": "house"}, holy=True
    ),
    "inauguration_stone": kind(
        "the inauguration stone of {house} at {place}, a holy place",
        AT | {"house": "house"},
        holy=True,
    ),
    "founders_tomb": kind(
        "the tomb of {ruler}, founder of {house}, at {place}, a holy place",
        AT | {"house": "house", "ruler": "ruler"},
        holy=True,
    ),
    "victory_chapel": kind(
        "a chapel of {victor} at {place}, where it won its war, a holy place",
        AT | {"victor": "place", "about": "[event]"},
        holy=True,
    ),
    "fallen_cairn": kind(
        "a cairn for the fallen at {place}, a holy place", AT | {"about": "[event]"}, holy=True
    ),
    "tribute_stone": kind(
        "a tribute stone at {place}, where {overlord} took its due",
        AT | {"overlord": "place", "about": "[event]"},
    ),
    "broken_yoke": kind(
        "a broken yoke kept at {place} from the rule of {overlord}",
        AT | {"overlord": "place", "about": "[event]"},
    ),
    "empty_hall": kind("an empty royal hall at {place}", AT),
    "partition_stone": kind(
        "a partition stone at {place} for {breakaways}",
        AT | {"breakaways": "[place]", "about": "[event]"},
    ),
}
CUSTOMS = {
    "flight_day": kind(
        "{people} at {place} keep a day for the flight of {year}, led by {figure}",
        AT | {"people": "people?", "about": "[event]", "figure": "figure"},
        {"year": "int"},
    ),
    "hill_oath": kind(
        "{people} at {place} swear to marry within the hills",
        AT | {"people": "people?", "about": "[event]"},
    ),
    "blood_price": kind(
        "{places} keep the blood price of {amount} that ended their feud",
        {"places": "[place]", "about": "[event]"},
        {"amount": "float"},
    ),
    "enmity": kind("{peoples} keep an old enmity", {"peoples": "[people?]", "about": "[event]"}),
    "lament": kind(
        "{place} sings a lament for {figure}", AT | {"about": "[event]", "figure": "figure"}
    ),
    "mothers_day": kind(
        "{places} keep a day for {origin}, the place that founded them",
        {"places": "[place]", "origin": "place"},
    ),
    "plague_vow": kind(
        "{place} keeps the vow {figure} made in the sickness of {year}",
        AT | {"about": "[event]", "figure": "figure"},
        {"year": "int"},
    ),
    "common_granary": kind("{place} keeps a common granary", AT | {"about": "[event]"}),
    "bread_dole": kind(
        "{place} keeps a bread dole begun by {figure}",
        AT | {"about": "[event]", "figure": "figure"},
    ),
    "king_list": kind(
        "{place} keeps a king list of {house}: {rulers}, and {forgotten} forgotten",
        AT | {"house": "house", "rulers": "[ruler]"},
        {"forgotten": "int"},
    ),
    "liberation_day": kind(
        "{place} keeps a day for its freedom won in {year} under {ruler}",
        AT | {"ruler": "ruler?", "about": "[event]"},
        {"year": "int"},
    ),
    "oath_of_the_free": kind(
        "{place} swears never again to serve {overlord}",
        AT | {"overlord": "place", "about": "[event]"},
    ),
    "kept_crown": kind("{place} keeps the crown of {ruler}", AT | {"ruler": "ruler"}),
    "cadet_oath": kind(
        "{places} keep an oath of kinship with {realm}",
        {"places": "[place]", "realm": "place", "about": "[event]"},
    ),
    "sundering_lament": kind(
        "{place} sings a lament for {ruler} and the realm that broke",
        AT | {"ruler": "ruler", "about": "[event]"},
    ),
}
RAID = {"raid": "event", "raider": "place", "target": "place"}
CLAIMS = {
    "raid_justified": kind(
        "{raider} raided {target} in {year} ({outcome}), led by {leader}, because of {reason}",
        RAID | {"leader": "figure"},
        {"reason": "str", "outcome": "str", "year": "int"},
    ),
    "raid_unprovoked": kind(
        "{raider} raided {target} in {year} ({outcome}) without cause",
        RAID,
        {"outcome": "str", "year": "int"},
    ),
    "hills_gave_out": kind("the hills near {place} gave out", {"place": "place"}),
    "greatest_of_people": kind(
        "{place} was the greatest place of {people} in {year}",
        {"place": "place", "people": "people?"},
        {"year": "int"},
    ),
    "village_found_ore": kind("{place} found the ore it mined", {"place": "place"}),
    "shrank_after_mine": kind(
        "{place} shrank when its mine closed after {last_mined}",
        {"place": "place"},
        {"last_mined": "int"},
    ),
    "plague_emptied_town": kind(
        "the plague emptied {place} after {after}", {"place": "place"}, {"after": "int"}
    ),
    "sickness_passed_us": kind(
        "the sickness that struck {struck} in {year} passed {place} by",
        {"place": "place", "struck": "place"},
        {"year": "int"},
    ),
    "hunger_cause": kind(
        "{place} went hungry in {year} because of {cause}",
        {"place": "place"},
        {"year": "int", "cause": "str"},
    ),
    "treasure_in_ruins": kind("gold lies buried in the ruins of {village}", {"village": "place"}),
    "village_lost_to": kind(
        "{village} was lost to {cause} in {year}",
        {"village": "place"},
        {"year": "int", "cause": "str"},
    ),
    "ancestor_found_ore": kind(
        "an ancestor of {place}, {finder}, found {deposit}",
        {"place": "place", "deposit": "deposit", "finder": "figure"},
    ),
    "beast_found_ore": kind(
        "an animal found {deposit} near {place}", {"place": "place", "deposit": "deposit"}
    ),
    "kept_their_grain": kind(
        "{accused} kept its grain while {place} starved in {famine}",
        {"place": "place", "accused": "place", "famine": "situation"},
        {"decades": "[int]"},
    ),
    "took_in_hungry": kind(
        "{place} took in the hungry of {famine}", {"place": "place", "famine": "situation"}
    ),
    "none_died_here": kind(
        "no one died at {place} in {famine}",
        {"place": "place", "famine": "situation"},
        {"decades": "[int]"},
    ),
    "unbroken_line": kind(
        "the rulers of {place} have been of one unbroken line, {house}, since {since}",
        {"place": "place", "house": "house"},
        {"since": "int"},
    ),
    "ruled_since": kind(
        "{place} has had rulers of its own since its founding in {year}",
        {"place": "place"},
        {"year": "int"},
    ),
    "never_conquered": kind("{place} was never conquered", {"place": "place"}),
    "land_was_ours": kind(
        "{conquered} was the land of {place} before {place} took it in {year}",
        {"place": "place", "conquered": "place"},
        {"year": "int"},
    ),
    "fell_while_divided": kind(
        "{place} fell to {conqueror} in {year} because it was divided",
        {"place": "place", "conqueror": "place"},
        {"year": "int"},
    ),
    "restored_line": kind(
        "the old line of {place} was restored when it threw off {overlord} in {year}",
        {"place": "place", "overlord": "place"},
        {"year": "int"},
    ),
}
FIGURES = {
    role: kind(gloss)
    for role, gloss in {
        "flight_leader": "led the flight to a refuge",
        "raid_leader": "led the raid",
        "elder": "set a treaty stone",
        "slain": "was slain in a feud",
        "founder": "founded a mother place",
        "vow_maker": "made a plague vow",
        "finder": "found the ore",
        "almsgiver": "gave alms in a famine",
    }.items()
}
SLOTS = {
    "name": kind(
        "a figure's name, in the language of its people as the lore is told; meaning gives "
        "each word's meaning in order",
        {"people": "people?"},
        {"meaning": "[str]"},
    ),
    "place_name": kind(
        "a place's name, formed in formed_in from the language its founding people spoke then, "
        "and changed with that language until aged_until, when another people held it or it was "
        "abandoned; meaning gives each word's meaning from words, or null for a root with none",
        {"place": "place", "people": "people?"},
        {"meaning": "[str?]", "formed_in": "int", "formed_as": "str", "aged_until": "int"},
    ),
    "people_name": kind(
        "a people's name for itself, formed in formed_in when the people arose",
        {"people": "people"},
        {"formed_in": "int", "formed_as": "str"},
    ),
    "famine_name": kind(
        "a famine's name: its epithet and the name of its worst-hit place; value is null and "
        "pattern is filled with the epithet and the place's name as the slots give it",
        {"situation": "situation", "place": "place"},
        {"features": "[str]", "epithet": "str", "source": "str", "pattern": "str"},
    ),
    "ruler_name": kind(
        "a ruler's name, in the language of its capital's people as it stood when the reign "
        "began, then its epithet: the rarest on its world of the features its reign earned, "
        "listed rarest first; meaning gives each word's meaning in order",
        {"ruler": "ruler", "people": "people?"},
        {"meaning": "[str]", "epithet": "str?", "features": "[str]"},
    ),
    "house_name": kind(
        "a house's name, formed in formed_in from its seat's language then and changed with it "
        "since; meaning gives each part's meaning",
        {"house": "house", "people": "people?"},
        {"meaning": "[str]", "formed_in": "int", "formed_as": "str"},
    ),
    "realm_name": kind(
        "a realm's name, by its capital, in the language of the capital's people as the lore is "
        "told; meaning gives each part's meaning, or null for a root with none",
        {"capital": "place", "people": "people?"},
        {"meaning": "[str?]"},
    ),
}
# Library 5: myths held from year 0 (docs/mythology.md). Their kinds follow library 4's.
SITUATIONS["people_myths"] = kind(
    "the myths of {people}, whose first hearth is {hearth}, told by a living people, carried "
    "only by a living daughter people, or lost",
    {"people": "people", "hearth": "place", "parent": "people?"},
    {"born": "int", "told": "str"},
    {"myths": "[myth]", "deities": "[figure]"},
)
HOLY_ROLES = {"people": "people", "deity": "figure?", "myth": "myth"}
HOLY_VALUES = {"feature": "str", "x": "int", "y": "int", "kept": "bool"}
for _kind, _gloss in myth.HOLY.items():
    ENTITIES[_kind] = kind(
        _gloss + "; kept while a living place of its people lies within 10 km",
        HOLY_ROLES,
        HOLY_VALUES,
        holy=True,
    )
MYTH_CLAIM = {"people": "people", "place": "place"}
COVENANT = {"promise": "str", "duty": "str"}
CLAIMS |= {
    "covenant_kept": kind(
        "{people}'s covenant held from {since}: {promise}",
        MYTH_CLAIM,
        COVENANT | {"since": "int"},
        judged="history",
    ),
    "punished_for": kind(
        "{people}'s covenant broke in {year} because it did not keep its duty: {duty}",
        MYTH_CLAIM,
        COVENANT | {"year": "int", "lapse": "str"},
        judged="history",
    ),
    "here_from_the_first": kind(
        "{people} has lived at {place} since the beginning", MYTH_CLAIM, judged="history"
    ),
}
FIGURES["deity"] = kind("a deity of its people's myths, whose spheres the myths record")
SLOTS["deity_name"] = kind(
    "a deity's name, formed in formed_in from its first people's language then, as the sounds "
    "formed_sounds, and changed with each people's language since; a daughter people's deity is "
    "cognate_of its parent's",
    {"people": "people", "cognate_of": "slot?"},
    {"meaning": "[str]", "formed_in": "int", "formed_as": "str", "formed_sounds": "str"},
)
# Library 6: Common names (docs/common-tongue.md).
SLOTS["common_name"] = kind(
    "a name in Common, the trade speech rendered as English, for the native name slot it is of: "
    "a calque of a name still transparent to its holders (words gives its meanings in English "
    "order), the native name kept, a realm's kind and capital, or a native name with an English "
    "epithet; fallback says why a calque is not the first choice of English words, or why a "
    "transparent name was half translated or kept. A calque or house has a value. Any other "
    "Common name has a null value and a pattern: {of} is the native slot's text, {place} and "
    "{capital} the Common name of that place",
    {"of": "slot", "place": "place?", "capital": "place?"},
    {"how": "str", "words": "[str]", "fallback": "str?", "pattern": "str?"},
)
MYTHS = {
    "parts": myth.PARTS,
    "motifs": myth.MOTIFS,
    "changes": myth.CHANGES,
    "promises": myth.PROMISES,
    "duties": myth.DUTIES,
    "lapses": myth.LAPSES,
    "spheres": sorted(myth.SPHERE_WORDS),
    "told": {
        "living": "its people lives in told_in",
        "carried": "its people is gone but a daughter people that inherited it lives",
        "lost": "no people that holds it, or a daughter of it, lives",
    },
    "status": {
        "belief": "an episode before year 0, which the history cannot judge: belief only",
        "told": "an episode at the founding, which the history records",
    },
    "thresholds": {
        "homeland_km": myth.HOMELAND_KM,
        "near_km": myth.NEAR_KM,
        "kept_km": myth.KEPT_KM,
        "high_m": myth.HIGH_M,
        "cold_c": myth.COLD_C,
        "dry_moisture": myth.DRY,
        "wet_moisture": myth.WET,
        "cover_share": myth.COVER,
        "marsh_share": myth.MARSH,
    },
}
FIELDS = {
    "claims": {
        "speaker": "the living place that tells the claim, or once it is gone the living people "
        "that carries it",
        "basis": "[event]",
        "status": "true, false or unsupported, judged from the history",
        "told_in": "year the claim is told",
        "living_memory": "whether the event lies within living memory of told_in",
    },
    "places": {"name": "the place's name slot", "realm": "the name slot of the realm it headed"},
    "rulers": {
        "name": "the ruler's name slot",
        "began": "founded, heir, contested, breakaway, rebellion or restored",
        "ended": "died, conquered, submitted, fell, diminished (its capital headed no other place) "
        "or null while reigning in told_in",
    },
    "houses": {"name": "the house's name slot", "founded": "the year its first reign began"},
    "peoples": {
        "name": "the people's name slot",
        "language": "the year its language was born, the people whose language it descends "
        "from if any, its dated sound changes, its word order, compound order, affixes, tense and "
        "case markers (an adposition comes after its noun where postpositions is true), its "
        "quality scores, how it writes each of the words, and for a living people a dictionary "
        "giving each word's origin: native, inherited, replaced, coined from parts or borrowed "
        "from a people, with the year it took its form and the event that gave it",
    },
}
FIELDS["common"] = {
    "based_on": "the people whose tongue Common grew from: the one holding most households in "
    "the largest trade network in told_in, or null if that network holds under min_share of "
    "living households and Common is only a convention of the telling",
    "since": "the year of that people's first market or city in the network, else 0",
    "network": "the living places joined by routes that carried goods in told_in",
    "words": "the English words Common names use for each meaning",
    "allow": "words cleared of the bad-word filter after review",
}
FIELDS["filter"] = {
    "source": "the word lists names are checked against, kept in the repository",
    "used": "entries used per list: those spelled in the letters a-z once accents are removed",
    "unusable": "entries per list in other scripts or with spaces or digits",
    "short_whole_word_only": "entries this long or shorter match only a whole word",
    "rejected": "name slots whose draw rejected a name spelling a listed word, and how many",
}
FIELDS["myths"] = {
    "kind": "creation or origin",
    "born": "the year the myth's people arose: 0 for a founding people",
    "parent": "the myth it was inherited from, as it stood in born",
    "hearth": "the people's first hearth: its founding site or refuge",
    "told": "living, carried or lost",
    "changes": "dated transformations from the parent myth; episode counts the parent's episodes",
    "episodes": "in order: part, motif, time (before year 0, or the founding), status, the deity, "
    "the anchor's feature and cell (with the people whose homeland it is, for a beginning a "
    "daughter remembers from an earlier homeland), the holy place it hallowed, and values",
    "deities": "on the creation myth: each deity's figure, spheres, whether chief, and fate "
    "(god, spirit, or cast_out)",
}
VOCABULARY = {
    "fields": FIELDS,
    "situations": SITUATIONS,
    "figures": FIGURES,
    "entities": ENTITIES,
    "customs": CUSTOMS,
    "claims": CLAIMS,
    "slots": SLOTS,
    "words": MEANINGS,
    "modules": {m[0]: {"situation": m[1], "group": m[2]} for m in MODULES}
    | ALWAYS
    | {"myth": {"situation": "people_myths", "group": "myth"}},
    "myths": MYTHS,
}
