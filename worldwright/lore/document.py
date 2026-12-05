"""The lore file, schema worldwright-lore/1, written beside the history it refers to.

Every reference is a typed string, kind:id, such as place:151307 or event:e2185. The file declares
where each kind resolves and a vocabulary of every situation, entity and custom kind, claim
predicate, figure role and slot kind, so a reader needs no knowledge of the library to use it.
"""

import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from .modules import ALWAYS, LIBRARY, MODULES, PROVIDERS, SETTINGS, build
from .names import MEANINGS
from .sift import TOLD_IN

SCHEMA = "worldwright-lore/1"
FILE = "lore.json.gz"

REFERENCES = {
    "place": {"in": "history", "table": "sites", "key": "id", "id": "int"},
    "event": {"in": "history", "table": "events", "key": "id", "id": "str"},
    "people": {"in": "history", "table": "peoples", "key": "id", "id": "int"},
    "shock": {"in": "history", "table": "geography.shocks", "key": "id", "id": "str"},
    "deposit": {"in": "history", "table": "geography.deposits", "key": "cell", "id": "int"},
    "situation": {"in": "lore", "table": "situations", "key": "id", "id": "str"},
    "figure": {"in": "lore", "table": "figures", "key": "id", "id": "str"},
    "entity": {"in": "lore", "table": "entities", "key": "id", "id": "str"},
    "custom": {"in": "lore", "table": "customs", "key": "id", "id": "str"},
    "claim": {"in": "lore", "table": "claims", "key": "id", "id": "str"},
    "slot": {"in": "lore", "table": "slots", "key": "id", "id": "str"},
}

# Vocabulary. Roles map to a reference kind: "place", "place?" (may be empty) or "[place]" (a list).
# Values map to a literal type. Situations keep their participants in roles and other references
# in links. Glosses are authored text with {role} and {value} placeholders.


def kind(gloss, roles=None, values=None, links=None):
    out = {"gloss": gloss, "roles": roles or {}, "values": values or {}}
    if links is not None:
        out["links"] = links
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
        "a famine's name: its epithet and the name of its worst-hit place",
        {"situation": "situation", "place": "place"},
        {"features": "[str]", "epithet": "str", "source": "str"},
    ),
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
    "places": {"name": "the place's name slot"},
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
VOCABULARY = {
    "fields": FIELDS,
    "situations": SITUATIONS,
    "figures": FIGURES,
    "entities": ENTITIES,
    "customs": CUSTOMS,
    "claims": CLAIMS,
    "slots": SLOTS,
    "words": MEANINGS,
    "modules": {m[0]: {"situation": m[1], "group": m[2]} for m in MODULES} | ALWAYS,
}
VALUE_TYPES = {"int": (int,), "float": (float, int), "str": (str,), "bool": (bool,)}


# Writer


def plain(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def encode_ref(spec, value, where):
    base = spec.strip("[]?")
    if value is None:
        if "?" not in spec:
            raise ValueError(f"{where}: empty {base}")
        return None
    want = int if REFERENCES[base]["id"] == "int" else str
    if type(value) is not want:
        raise ValueError(f"{where}: {value!r} is not a {base} id")
    if base == "slot":
        if not value.startswith("slot:"):
            raise ValueError(f"{where}: {value!r} is not a slot")
        return value
    return f"{base}:{value}"


def split(obj, declared, where, skip=()):
    """Sort an object's keys into roles, links and values by its declaration; fail on others."""
    out = {"roles": {}, "links": {}, "values": {}}
    for key, value in obj.items():
        if key in skip:
            continue
        value = plain(value)
        group = next((g for g in ("roles", "links") if key in declared.get(g, {})), None)
        if group:
            spec = declared[group][key]
            if spec.startswith("["):
                if not isinstance(value, list):
                    raise ValueError(f"{where}: {key} is not a list")
                out[group][key] = [encode_ref(spec, v, where) for v in value]
            else:
                out[group][key] = encode_ref(spec, value, where)
        elif key in declared.get("values", {}):
            spec = declared["values"][key]
            base, many = spec.strip("[]?"), spec.startswith("[")
            items = value if many else [value]
            if many and not isinstance(value, list):
                raise ValueError(f"{where}: {key} is not a list")
            for v in items:
                if v is None and "?" in spec:
                    continue
                if type(v) not in VALUE_TYPES[base]:
                    raise ValueError(f"{where}: {key}={v!r} is not {spec}")
            out["values"][key] = value
        else:
            raise ValueError(f"{where}: undeclared key {key}")
    return out


def people_of(rows, place):
    for year in sorted(rows[place], reverse=True):
        if "identity" in rows[place][year]:
            return int(np.argmax(rows[place][year]["identity"]))
    return None


def document(history, header, lore_record):
    """The worldwright-lore/1 document for lore built from history. header gives the world's
    generator, seed and climate kind, and the layers file the names read, if any."""
    out = {
        "schema": SCHEMA,
        "world": {
            "generator": header["generator"],
            "seed": header["seed"],
            "climate": header["climate"],
            "grid": history["geography"]["shape"],
            "km_per_cell": 1,
            "history": {
                "file": "history.json.gz",
                "schema": history["schema"],
                "sha256": history_digest(history),
            },
            **({"layers": header["layers"]} if "layers" in header else {}),
        },
        "library": LIBRARY,
        "settings": SETTINGS,
        "providers": PROVIDERS,
        "references": REFERENCES,
        "vocabulary": VOCABULARY,
    }
    if header["seed"] != history["seed"]:
        raise ValueError("the header's seed is not the history's")
    situations = []
    for s in lore_record["situations"]:
        d = SITUATIONS[s["kind"]]
        where = s["id"]
        roles = split(s["roles"], {"roles": d["roles"]}, where)["roles"]
        rest = split(
            s, {"links": d["links"], "values": d["values"]}, where, ("id", "kind", "roles")
        )
        situations.append(
            {
                "id": s["id"],
                "kind": s["kind"],
                "roles": roles,
                "links": rest["links"],
                "values": rest["values"],
            }
        )
    figures = []
    for f in lore_record["figures"]:
        figures.append(
            {
                "id": f["id"],
                "role": f["role"],
                "situation": encode_ref("situation", f["situation"], f["id"]),
                "people": encode_ref("people?", plain(f["people"]), f["id"]),
                "name": encode_ref("slot", f["name"], f["id"]),
            }
        )
        if set(f) != {"id", "role", "situation", "people", "name"}:
            raise ValueError(f"{f['id']}: unexpected figure keys {sorted(f)}")
    located = {}
    for section, table in (("entities", ENTITIES), ("customs", CUSTOMS)):
        located[section] = []
        for item in lore_record[section]:
            parts = split(
                item, table[item["kind"]], item["id"], ("id", "kind", "situation", "module")
            )
            located[section].append(
                {
                    "id": item["id"],
                    "kind": item["kind"],
                    "situation": encode_ref("situation", item["situation"], item["id"]),
                    "module": item["module"],
                    "roles": parts["roles"],
                    "values": parts["values"],
                }
            )
    claims = []
    for c in lore_record["claims"]:
        a = c["assertion"]
        parts = split(a, CLAIMS[a["predicate"]], c["id"], ("predicate",))
        ((speaker_kind, speaker),) = c["speaker"].items()
        if set(c) != {
            "id",
            "speaker",
            "situation",
            "about",
            "assertion",
            "truth",
            "told_in",
            "living_memory",
        }:
            raise ValueError(f"{c['id']}: unexpected claim keys {sorted(c)}")
        assert c["truth"] in ("true", "false", "unsupported")
        claims.append(
            {
                "id": c["id"],
                "situation": encode_ref("situation", c["situation"], c["id"]),
                "speaker": encode_ref(speaker_kind, plain(speaker), c["id"]),
                "predicate": a["predicate"],
                "roles": parts["roles"],
                "values": parts["values"],
                "basis": [encode_ref("event", e, c["id"]) for e in c["about"]],
                "status": c["truth"],
                "told_in": c["told_in"],
                "living_memory": c["living_memory"],
            }
        )
    slots = []
    for key, slot in lore_record["slots"].items():
        parts = split(slot, SLOTS[slot["kind"]], key, ("kind", "provider", "generation", "value"))
        if slot["provider"] != PROVIDERS[slot["kind"]]:
            raise ValueError(f"{key}: provider {slot['provider']}")
        slots.append(
            {
                "id": key.removeprefix("slot:"),
                "kind": slot["kind"],
                "provider": slot["provider"],
                "generation": slot["generation"],
                "value": slot["value"],
                "roles": parts["roles"],
                "values": parts["values"],
            }
        )
    applied = [
        {
            "situation": encode_ref("situation", a["situation"], "applied"),
            "module": a["module"],
            "group": a["group"],
        }
        for a in lore_record["applied"]
    ]
    identities = [
        {"place": f"place:{p}", "identity": i}
        for p, kinds in lore_record["identities"].items()
        for i in kinds
    ]
    # Digests of the places and peoples the lore refers to.
    places, peoples = set(), set()
    for group in (situations, figures, located["entities"], located["customs"], claims, slots):
        for item in group:
            for ref in all_refs(item):
                k, _, ident = ref.partition(":")
                if k == "place":
                    places.add(int(ident))
                elif k == "people":
                    peoples.add(int(ident))
    places |= {int(i["place"].split(":")[1]) for i in identities}
    sites = {s["id"]: s for s in history["sites"]}
    rows = {}
    for snap in history["snapshots"]:
        for row in snap["sites"]:
            rows.setdefault(row["id"], {})[snap["year"]] = row
    width = history["geography"]["shape"][1]
    named = {
        (slot["kind"], slot.get("place", slot["people"])): key
        for key, slot in lore_record["slots"].items()
        if slot["kind"] in ("place_name", "people_name")
    }
    place_rows = []
    for p in sorted(places):
        last = rows[p].get(TOLD_IN)
        place_rows.append(
            {
                "id": p,
                "x": sites[p]["cell"] % width,
                "y": sites[p]["cell"] // width,
                "site_kind": sites[p]["kind"],
                "founded": sites[p]["founded"],
                "parent": None if sites[p]["parent"] is None else f"place:{sites[p]['parent']}",
                "living": last is not None and not last["abandoned"],
                "people": people_of(rows, p),
                "name": named[("place_name", p)],
            }
        )
    people_rows = []
    for k in sorted(peoples):
        src = history["peoples"][k]
        row = {"id": k, "founder": f"place:{src['founder']}"}
        if "year" in src:
            row |= {"arose": src["year"], "fled_from": f"place:{src['fled_from']}"}
        language = lore_record["languages"][k]
        parent = language["parent"]
        row |= {
            "name": named[("people_name", k)],
            "language": language | {"parent": None if parent is None else f"people:{parent}"},
        }
        people_rows.append(row)
    out |= {
        "places": place_rows,
        "peoples": people_rows,
        "identities": identities,
        "situations": situations,
        "figures": figures,
        "entities": located["entities"],
        "customs": located["customs"],
        "claims": claims,
        "slots": slots,
        "applied": applied,
    }
    return out


def all_refs(item):
    out = []
    for group in ("roles", "links"):
        for value in item.get(group, {}).values():
            out += [v for v in (value if isinstance(value, list) else [value]) if v is not None]
    for field in ("situation", "speaker", "name", "people"):
        if isinstance(item.get(field), str):
            out.append(item[field])
    return out + item.get("basis", [])


def history_digest(history):
    text = json.dumps(history, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def save(path, doc):
    """Compact UTF-8 JSON, gzipped with a fixed timestamp so repeat runs give the same bytes."""
    text = json.dumps(doc, allow_nan=False, separators=(",", ":"), ensure_ascii=False)
    with gzip.GzipFile(path, "wb", compresslevel=3, mtime=0) as target:
        target.write(text.encode("utf-8"))


def regional_lore(history, header, layers=None):
    """Build the lore of a saved history and return its document. layers is the path of the
    region's saved layers, which place names read for the ground."""
    if layers is None:
        return document(history, header, build(history))
    digest = hashlib.sha256(Path(layers).read_bytes()).hexdigest()
    header = header | {"layers": {"file": Path(layers).name, "sha256": digest}}
    with np.load(layers, allow_pickle=False) as saved:
        return document(history, header, build(history, layers=dict(saved)))
