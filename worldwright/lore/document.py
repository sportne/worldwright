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

from ..history.rulers import recorded
from . import myth
from .modules import LIBRARY, PROVIDERS, SETTINGS, build
from .sift import TOLD_IN
from .vocabulary import CLAIMS, CUSTOMS, ENTITIES, REFERENCES, SITUATIONS, SLOTS, VOCABULARY

SCHEMA = "worldwright-lore/1"
FILE = "lore.json.gz"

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


def settlement_tables(history, lore_record, identities, groups):
    """Describe each referenced place and people from the historical census."""
    places, peoples = set(), set()
    for group in groups:
        for item in group:
            for ref in all_refs(item):
                k, _, ident = ref.partition(":")
                if k == "place":
                    places.add(int(ident))
                elif k == "people":
                    peoples.add(int(ident))
    places |= {int(i["place"].split(":")[1]) for i in identities}
    places |= {r["polity"] for r in lore_record.get("rulers", [])}
    places |= {h["seat"] for h in lore_record.get("houses", [])}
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
    realms = set(lore_record.get("realms", []))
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
            | ({"realm": f"slot:realm{p}:name"} if p in realms else {})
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
    return place_rows, people_rows


def dynasty_tables(history, lore_record):
    ruler_rows = [
        {
            "id": r["id"],
            "polity": f"place:{r['polity']}",
            "house": f"house:{r['house']}",
            "start": r["start"],
            "end": r["end"],
            "began": r["began"],
            "ended": r["ended"],
            "name": f"slot:{r['id']}:name",
        }
        for r in lore_record.get("rulers", [])
    ]
    reigns = {r["id"]: r for r in recorded(history)["reigns"]}
    house_rows = [
        {
            "id": h["id"],
            "seat": f"place:{h['seat']}",
            "founded": reigns[h["founder"]]["start"],
            "cadet_of": f"house:{h['cadet_of']}" if "cadet_of" in h else None,
            "name": f"slot:{h['id']}:name",
        }
        for h in lore_record.get("houses", [])
    ]
    return ruler_rows, house_rows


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
    groups = (situations, figures, located["entities"], located["customs"], claims, slots)
    place_rows, people_rows = settlement_tables(history, lore_record, identities, groups)
    ruler_rows, house_rows = dynasty_tables(history, lore_record)
    myths = [encode_myth(m) for m in lore_record.get("myths", [])]
    c = lore_record["common"]
    common_section = c | {
        "based_on": None if c["based_on"] is None else f"people:{c['based_on']}",
        "network": [f"place:{p}" for p in c["network"]],
    }
    out |= {
        "places": place_rows,
        "peoples": people_rows,
        "rulers": ruler_rows,
        "houses": house_rows,
        "identities": identities,
        "situations": situations,
        "figures": figures,
        "entities": located["entities"],
        "customs": located["customs"],
        "claims": claims,
        "slots": slots,
        "applied": applied,
        "myths": myths,
        "common": common_section,
        "filter": lore_record["filter"],
    }
    return out


def encode_myth(m):
    def ref(kind, value):
        return None if value is None else f"{kind}:{value}"

    where = m["id"]
    for e in m["episodes"]:
        if e["motif"] not in myth.MOTIFS:
            raise ValueError(f"{where}: unknown motif {e['motif']}")
    return {
        "id": m["id"],
        "people": encode_ref("people", m["people"], where),
        "kind": m["kind"],
        "born": m["born"],
        "parent": ref("myth", m["parent"]),
        "hearth": encode_ref("place", m["hearth"], where),
        "told": m["told"],
        "changes": [
            {k: (ref("figure", v) if k == "deity" else v) for k, v in c.items()}
            for c in m["changes"]
        ],
        "episodes": [
            e | {"deity": ref("figure", e["deity"]), "entity": ref("entity", e["entity"])}
            for e in m["episodes"]
        ],
        "deities": [d | {"figure": ref("figure", d["figure"])} for d in m["deities"]],
    }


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
