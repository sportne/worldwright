"""Check a lore file against the history it refers to.

Separate code from the builder: it reads the file through worldwright.lore.reader, resolves every
history reference, compares place and people digests, and judges every claim's status again from
the recorded events. Usage: python tests/check_lore.py REGION [REGION ...]
"""

import argparse
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from worldwright.history.rulers import recorded  # noqa: E402
from worldwright.lore.document import FILE, all_refs  # noqa: E402
from worldwright.lore.modules import EPITHETS, HOARD_KM, HOARD_STORES, SINCE_FOUNDING  # noqa: E402
from worldwright.lore.reader import SECTIONS, LoreFile  # noqa: E402
from worldwright.lore.sift import (  # noqa: E402
    BLOW_KM,
    BLOW_YEARS,
    CONQUERED,
    DEPOSIT_KM,
    HUNGER,
    LONG_REIGN,
    REGION_PLAGUE,
)


def plain_values(lore, item):
    """A record's roles and values as one dict of bare ids and literals."""
    out = {}
    for group in ("roles", "links"):
        for key, value in item.get(group, {}).items():
            if isinstance(value, list):
                out[key] = [None if r is None else lore.parse(r)[1] for r in value]
            else:
                out[key] = None if value is None else lore.parse(value)[1]
    return out | item.get("values", {})


def check_lore(record, lore):
    """Return the failures: every way the lore file disagrees with the history."""
    failures = [f"reader: {p}" for p in lore.problems]
    events = {e["id"]: (i, e) for i, e in enumerate(record["events"])}
    sites = {s["id"]: s for s in record["sites"]}
    snaps = {snap["year"]: {r["id"]: r for r in snap["sites"]} for snap in record["snapshots"]}
    rows = defaultdict(dict)
    for year, snap in snaps.items():
        for pid, r in snap.items():
            rows[pid][year] = r
    width = record["geography"]["shape"][1]
    told = lore.settings["told_in"]
    known = {
        "place": set(sites),
        "event": set(events),
        "people": {p["id"] for p in record["peoples"]},
        "shock": {s["id"] for s in record["geography"]["shocks"]},
        "deposit": {d["cell"] for d in record["geography"]["deposits"]},
    }
    rulers = recorded(record)
    reigns = {r["id"]: r for r in rulers["reigns"]}
    houses = {h["id"]: h for h in rulers["houses"]}
    known |= {"ruler": set(reigns), "house": set(houses)}
    reigns_at = defaultdict(list)
    for r in rulers["reigns"]:
        reigns_at[r["polity"]].append(r)
    figures = {f["id"] for f in lore.data["figures"]}

    # References, header and digests
    refs = [(item["id"], r) for s in SECTIONS for item in lore.data[s] for r in all_refs(item)]
    for p in lore.data["places"]:
        refs += [(p["id"], f"place:{p['id']}")] + ([(p["id"], p["parent"])] if p["parent"] else [])
    for p in lore.data["peoples"]:
        refs += [(p["id"], f"people:{p['id']}"), (p["id"], p["founder"])]
        refs += [(p["id"], p["fled_from"])] if "fled_from" in p else []
    for owner, ref in refs:
        kind, ident = lore.parse(ref)
        if kind in known and ident not in known[kind]:
            failures.append(f"{owner}: {ref} not in the history")
    text = json.dumps(record, allow_nan=False, separators=(",", ":"))
    if lore.world["history"]["sha256"] != hashlib.sha256(text.encode("utf-8")).hexdigest():
        failures.append("history digest differs")
    if lore.world["seed"] != record["seed"] or lore.world["history"]["schema"] != record["schema"]:
        failures.append("world header differs from the history")

    def major(place, year):
        r = snaps.get(year, {}).get(place)
        return None if r is None or "identity" not in r else int(np.argmax(r["identity"]))

    def last_people(place):
        return next(
            (
                major(place, y)
                for y in sorted(rows[place], reverse=True)
                if major(place, y) is not None
            ),
            None,
        )

    def alive(place, year=told):
        r = snaps.get(year, {}).get(place)
        return r is not None and not r["abandoned"]

    for p in lore.data["places"]:
        s = sites.get(p["id"])
        if s is None:
            continue
        want = {
            "x": s["cell"] % width,
            "y": s["cell"] // width,
            "site_kind": s["kind"],
            "founded": s["founded"],
            "parent": None if s["parent"] is None else f"place:{s['parent']}",
            "living": alive(p["id"]),
            "people": last_people(p["id"]),
        }
        if {k: p[k] for k in want} != want:
            failures.append(f"place {p['id']} digest differs from the history")
    for p in lore.data["peoples"]:
        src = record["peoples"][p["id"]]
        if p["founder"] != f"place:{src['founder']}" or p.get("arose") != src.get("year"):
            failures.append(f"people {p['id']} digest differs from the history")
    for r in lore.data.get("rulers", []):
        src = reigns.get(r["id"])
        want = src and dict(src, polity=f"place:{src['polity']}", house=f"house:{src['house']}")
        if src is None or any(r[k] != want[k] for k in ("polity", "house", "start", "end")):
            failures.append(f"ruler {r['id']} digest differs from the history")
        elif (r["began"], r["ended"]) != (src["began"], src["ended"]):
            failures.append(f"ruler {r['id']} digest differs from the history")
    for h in lore.data.get("houses", []):
        src = houses.get(h["id"])
        if src is None or (h["seat"], h["founded"]) != (
            f"place:{src['seat']}",
            reigns[src["founder"]]["start"],
        ):
            failures.append(f"house {h['id']} digest differs from the history")

    # Claims judged again from the events
    def dist(a, b):
        return float(np.hypot(*np.subtract(divmod(a, width), divmod(b, width))))

    loss = {
        (e["site"], e["year"]): e["details"]
        for _, e in events.values()
        if e["type"] == "population_loss"
    }

    def frac(p, y, key):
        d = loss.get((p, y))
        return 0.0 if d is None or d["before"] <= 0 else d[key] / d["before"]

    def struck(p, start, end, kind):
        if kind == "raid":
            return any(
                e["type"] == "raid" and e["site"] == p and start <= e["year"] <= end
                for e in record["events"]
            )
        key, cut = (
            ("disease_losses", REGION_PLAGUE)
            if kind == "plague"
            else ("deprivation_losses", HUNGER)
        )
        return any(frac(p, y, key) >= cut for y in snaps if start <= y <= end)

    shocks = {s["id"]: s for s in record["geography"]["shocks"]}
    famine = {
        s["id"]: plain_values(lore, s)
        for s in lore.data["situations"]
        if s["kind"] == "regional_famine"
    }
    starving = defaultdict(float)
    moved = defaultdict(list)
    for _, e in events.values():
        if e["type"] == "population_loss":
            starving[(e["site"], e["year"])] += e["details"]["deprivation_losses"]
        elif e["type"] == "migration" and e["details"]["cause"] == "food shortage":
            moved[e["details"]["destination"]].append((e["site"], e["year"]))

    def famine_years(sid):
        out = set()
        for k in famine[sid]["shocks"]:
            out.update(range(shocks[k]["year"], shocks[k]["end"] + 10, 10))
        return sorted(out)

    def famine_hit(place, sid):
        out = set()
        for k in famine[sid]["shocks"]:
            shock = shocks[k]
            for y in range(shock["year"], shock["end"] + 10, 10):
                if dist(place, shock["cell"]) < shock["radius_km"] and alive(place, y - 10):
                    out.add(y)
        return out

    living_peoples = {major(q, told) for q in sites if alive(q)} - {None}

    def polity(place, year):
        r = snaps.get(year, {}).get(place)
        return None if r is None else r.get("polity")

    takers = {"war": "attacker", "submission": "overlord", "territorial_submission": "overlord"}
    by_year_site = defaultdict(list)
    for _, e in events.values():
        by_year_site[(e["year"], e.get("site"))].append(e)

    def conquered_ever(place):
        """Whether a census ever found place in a polity that took it from its last one."""
        years = sorted(rows[place])
        for a, b in pairwise(years):
            was, now = polity(place, a), polity(place, b)
            if was is not None and now is not None and was != now:
                for e in by_year_site[(b, was)]:
                    if e["type"] in takers and e["details"][takers[e["type"]]] == now:
                        return True
        return False

    myth_failures, myth_wants = check_myths(record, lore, rows, major, alive, living_peoples)
    failures += myth_failures
    for c in lore.data["claims"]:
        cid, a = c["id"], plain_values(lore, c)
        predicate, p = c["predicate"], a.get("place")
        want = None
        if predicate in ("raid_justified", "raid_unprovoked"):
            index, e = events[a["raid"]]
            d = e["details"]
            if (a["year"], a["raider"], a["target"], a["outcome"]) != (
                e["year"],
                d["raider"],
                e["site"],
                d["outcome"],
            ):
                failures.append(f"{cid} does not match its raid")
            earlier = any(
                x["type"] == "raid"
                and x["site"] == a["raider"]
                and x["details"]["raider"] == a["target"]
                for x in record["events"][:index]
            )
            provoked = bool(d.get("revenge")) or earlier
            if predicate == "raid_unprovoked":
                want = "false" if provoked else "true"
            else:
                if a.get("leader") not in figures:
                    failures.append(f"{cid} has no raid leader")
                if a["reason"] == "retaliation":
                    want = "true" if provoked else "false"
                elif a["reason"] == "land":
                    home = sites[a["target"]]
                    same = home["parent"] is not None and major(
                        home["parent"], home["founded"]
                    ) == major(a["raider"], a["year"])
                    want = "true" if same else "false"
                else:
                    want = "unsupported"
        elif predicate == "hills_gave_out":
            near = {
                d["cell"]
                for d in record["geography"]["deposits"]
                if dist(d["cell"], p) <= DEPOSIT_KM
            }
            gone = any(
                x["type"] == "ore_exhausted" and x["details"]["deposit"] in near
                for x in record["events"]
            )
            want = "true" if gone else "false"
        elif predicate == "greatest_of_people":
            snap = snaps[a["year"]]
            mine = snap[p]["households"]
            top = all(
                r["households"] < mine
                for q, r in snap.items()
                if q != p and not r["abandoned"] and major(q, a["year"]) == a["people"]
            )
            want = "true" if top else "false"
        elif predicate == "village_found_ore":
            found = any(
                e["type"] == "ore_found"
                and e["details"]["finder"] == p
                and dist(e["details"]["deposit"], p) <= DEPOSIT_KM
                for e in record["events"]
            )
            want = "true" if found else "false"
        elif predicate == "shrank_after_mine":
            y = a["last_mined"]
            want = "true" if snaps[y + 20][p]["households"] < snaps[y][p]["households"] else "false"
        elif predicate == "plague_emptied_town":
            peak = max(snap[p]["households"] for snap in snaps.values() if p in snap)
            dead = sum(
                d["disease_losses"] for (q, y), d in loss.items() if q == p and y > a["after"]
            )
            want = "true" if dead >= 0.25 * peak else "false"
        elif predicate == "sickness_passed_us":
            want = "true" if frac(p, a["year"], "disease_losses") < 0.1 else "false"
        elif predicate == "hunger_cause":
            if a["cause"] == "failed_harvest":
                want = "unsupported"
            else:
                hit = any(
                    e["type"] == "shock_impact"
                    and e["site"] == p
                    and e["details"]["hazard"] == a["cause"]
                    and a["year"] - 20 < e["year"] <= a["year"]
                    for e in record["events"]
                )
                want = "true" if hit else "false"
        elif predicate == "village_lost_to":
            if a["cause"] == "unknown":
                want = "unsupported"
            else:
                start = a["year"] - BLOW_YEARS
                want = "true" if struck(a["village"], start, a["year"], a["cause"]) else "false"
                region = [q for q in sites if dist(q, a["village"]) <= BLOW_KM]
                if not any(struck(q, start, a["year"], a["cause"]) for q in region):
                    failures.append(f"{cid} names a blow that never struck the region")
        elif predicate == "ancestor_found_ore":
            ok = any(
                e["type"] == "ore_found"
                and e["details"]["finder"] == p
                and e["details"]["deposit"] == a["deposit"]
                for e in record["events"]
            )
            want = "true" if ok else "false"
            if a["finder"] not in figures:
                failures.append(f"{cid} has no finder")
        elif predicate in ("treasure_in_ruins", "beast_found_ore"):
            want = "unsupported"
        elif predicate == "unbroken_line":
            line = reigns_at[p]
            if not line or a["since"] != line[0]["start"] or line[-1]["house"] != a["house"]:
                failures.append(f"{cid} does not match the reigns at its place")
            # No other house held the seat: one house, never conquered or submitted.
            whole = len({x["house"] for x in line}) == 1 and not any(
                x["ended"] in ("conquered", "submitted") for x in line
            )
            want = "true" if whole else "false"
        elif predicate == "ruled_since":
            if a["year"] != sites[p]["founded"] or not reigns_at[p]:
                failures.append(f"{cid} does not match its place's founding")
            first = reigns_at[p][0]["start"] if reigns_at[p] else told
            want = "true" if first - a["year"] <= SINCE_FOUNDING else "false"
        elif predicate == "never_conquered":
            want = "false" if conquered_ever(p) else "true"
        elif predicate == "land_was_ours":
            took = any(
                e["type"] == "war" and e["details"]["attacker"] == p and e["details"]["annexed"]
                for e in by_year_site[(a["year"], a["conquered"])]
            )
            if not took:
                failures.append(f"{cid} names a conquest that did not happen")
            ours = any(polity(a["conquered"], y) == p for y in snaps if y < a["year"])
            want = "true" if ours else "false"
        elif predicate == "fell_while_divided":
            crisis = any(e["type"] == "succession_crisis" for e in by_year_site[(a["year"], p)])
            lost = any(
                e["type"] == "rebellion"
                and e["year"] == a["year"]
                and e["details"]["polity"] == p
                and e["details"]["succeeded"]
                for _, e in events.values()
            )
            want = "true" if crisis or lost else "false"
        elif predicate == "restored_line":
            risen = [
                r
                for r in reigns_at[p]
                if r["began"] == "rebellion"
                and r["start"] == a["year"]
                and events[r["start_event"]][1]["details"]["polity"] == a["overlord"]
            ]
            older = [r for r in risen if houses[r["house"]]["founder"] != r["id"]]
            want = "true" if older else "false"
        elif predicate == "none_died_here":
            if not famine_hit(p, a["famine"]):
                failures.append(f"{cid} speaker was not struck")
            died = sum(starving[(p, y)] for y in famine_years(a["famine"]))
            want = "true" if died == 0 else "false"
        elif predicate == "kept_their_grain":
            if (
                not famine_hit(a["accused"], a["famine"])
                or not famine_hit(p, a["famine"])
                or dist(p, a["accused"]) > HOARD_KM
            ):
                failures.append(f"{cid} accuses a place that was not a struck neighbour")
            years = famine_years(a["famine"])
            per = [
                r["stocks"] / r["households"]
                for y in years
                if (r := snaps.get(y, {}).get(a["accused"]))
                and not r["abandoned"]
                and r["households"] > 0
            ]
            stores = sum(per) / len(per) if per else 0.0
            died = sum(starving[(a["accused"], y)] for y in years)
            want = "true" if stores >= HOARD_STORES and died == 0 else "false"
        elif predicate == "took_in_hungry":
            came = [src for src, y in moved[p] if y in famine_hit(src, a["famine"])]
            want = "true" if came else "false"
            if famine_hit(p, a["famine"]):
                failures.append(f"{cid} haven was itself struck")
        elif predicate in MYTH_PREDICATES:
            want = myth_wants.get(cid)
            if want is None:
                failures.append(f"{cid} does not match its people's myths")
        else:
            failures.append(f"{cid}: no rule judges {predicate}")
        # A claim the vocabulary declares as belief is never judged; nothing judged from neither
        # the history nor the layers is ever true.
        judged = lore.vocabulary["claims"][predicate].get("judged")
        if judged == "belief" and c["status"] != "unsupported":
            failures.append(f"{cid} is belief but marked {c['status']}")
        if want is not None and c["status"] != want:
            failures.append(f"{cid} {predicate} marked {c['status']}, the history says {want}")
        if c["speaker"] is None:
            failures.append(f"{cid} has no speaker")
        else:
            kind, ident = lore.parse(c["speaker"])
            if kind == "place" and not alive(ident):
                failures.append(f"{cid} speaker is not living")
            if kind == "people" and ident not in living_peoples:
                failures.append(f"{cid} speaker is a people no living place holds")
    for item in lore.data["entities"]:
        if item["kind"] == "ruins" and alive(lore.parse(item["roles"]["place"])[1]):
            failures.append(f"{item['id']} ruins at a living place")
    failures += check_names(record, lore, rows, major) + check_rulers(record, lore)
    if lore.library["version"] >= "6":
        failures += check_common(record, lore, rows) + check_bad_words(lore)
    return failures


# Myths, from library 5 on (docs/mythology.md), checked apart from worldwright.lore.myth.
MYTH_PREDICATES = ("covenant_kept", "punished_for", "here_from_the_first")
HOMELAND_KM, NEAR_KM, KEPT_KM = 25, 2, 10
FAMILIES = {"grass": 0, "forest": 1, "alpine": 2, "marsh": 3}
HOLY_KINDS = ("creation_place", "emergence_place", "landing", "resting_stone", "sign_place")


def load_layers(lore):
    """The region's layers beside the lore file, if the header names them and they match."""
    spec = lore.world.get("layers")
    path = lore.path.parent / "layers.npz"
    if spec is None or not path.exists():
        return None
    if hashlib.sha256(path.read_bytes()).hexdigest() != spec["sha256"]:
        return None
    with np.load(path, allow_pickle=False) as saved:
        return dict(saved)


class Ground:
    """What the validator recomputes of a homeland from the layers."""

    def __init__(self, layers, thresholds):
        from worldwright.climate import BIOMES

        self.t = thresholds
        self.z, self.ocean = layers["elevation_m"], layers["ocean"]
        self.lake = layers["lake_id"] >= 0
        self.flow = layers["contributing_km2"]
        self.river = (self.flow >= 128) & ~self.ocean & ~self.lake
        self.temp, self.wet = layers["temperature_c"], layers["moisture_ratio"]
        fam = np.full(256, -1)
        fam[: len(BIOMES)] = [b[2] for b in BIOMES]
        self.family = fam[layers["biome_id"]]
        self.h, self.w = self.ocean.shape

    def cells(self, cell, km):
        y, x = divmod(cell, self.w)
        ys, xs = np.mgrid[
            max(0, y - km) : min(self.h, y + km + 1), max(0, x - km) : min(self.w, x + km + 1)
        ]
        keep = (ys - y) ** 2 + (xs - x) ** 2 <= km * km
        return ys[keep], xs[keep]

    def near(self, mask, cell):
        y, x = divmod(cell, self.w)
        n = NEAR_KM
        return bool(mask[max(0, y - n) : y + n + 1, max(0, x - n) : x + n + 1].any())

    def facts(self, hearth):
        ys, xs = self.cells(hearth, HOMELAND_KM)
        y, x = divmod(hearth, self.w)
        land = ~self.ocean[ys, xs]
        fam = self.family[ys, xs][land]
        z = self.z[ys, xs][land]
        t = self.t
        return {
            "sea": bool(self.ocean[ys, xs].any()),
            "high": bool(z.max() - self.z[y, x] >= t["high_m"]),
            "cold": bool(self.temp[y, x] < t["cold_c"]) or bool((fam == FAMILIES["alpine"]).any()),
            "dry": bool(self.wet[y, x] < t["dry_moisture"]),
            "wet": bool(self.wet[y, x] > t["wet_moisture"]),
            "marsh": float((fam == FAMILIES["marsh"]).mean()) >= t["marsh_share"],
            "forest": float((fam == FAMILIES["forest"]).mean()) >= t["cover_share"],
            "grass": float((fam == FAMILIES["grass"]).mean()) >= t["cover_share"],
            "lake": bool(self.lake[ys, xs].any()),
            "river": bool(self.river[ys, xs].any()),
        }

    def anchor_ok(self, feature, cell, hearth, fields):
        """Whether an anchor's feature holds at its cell for the homeland around hearth."""
        y, x = divmod(cell, self.w)
        hy, hx = divmod(hearth, self.w)
        d = float(np.hypot(y - hy, x - hx))
        land = not self.ocean[y, x] and not self.lake[y, x]
        if feature == "hearth":
            return cell == hearth
        if feature == "field":
            return cell in fields
        if d > HOMELAND_KM:
            return False
        ys, xs = self.cells(hearth, HOMELAND_KM)
        on_land = ~self.ocean[ys, xs]
        if feature == "peak":
            return land and self.z[y, x] >= self.z[ys, xs][on_land].max()
        if feature == "shore":
            return land and self.near(self.ocean, cell)
        if feature == "lake":
            return land and self.near(self.lake, cell)
        if feature == "water":
            return (
                land
                and d <= NEAR_KM
                and (self.near(self.ocean, cell) or self.near(self.lake, cell))
            )
        if feature == "river":
            rivers = self.river[ys, xs]
            return bool(self.river[y, x]) and self.flow[y, x] >= self.flow[ys, xs][rivers].max()
        if feature == "marsh":
            return land and self.family[y, x] == FAMILIES["marsh"]
        return False


def check_myths(record, lore, rows, major, alive, living):
    """Failures in the myths, and the status each myth claim should have."""
    failures, wants = [], {}
    myths = lore.myths
    if not myths:
        return failures, wants
    from worldwright.lore.language import Language, evolve

    vocab = lore.vocabulary["myths"]
    motifs = vocab["motifs"]
    peoples = record["peoples"]
    sites = {s["id"]: s for s in record["sites"]}
    width = record["geography"]["shape"][1]
    told_in = lore.settings["told_in"]
    figures = {f["id"]: f for f in lore.data["figures"]}
    entities = {e["id"]: e for e in lore.data["entities"]}
    slots = {s["id"]: s for s in lore.data["slots"]}
    layers = load_layers(lore)
    ground = None if layers is None else Ground(layers, vocab["thresholds"])
    if ground is None:
        failures.append("myths: the layers they read are missing or differ")
    fields = {}
    for e in record["events"]:
        if e["year"] > 0:
            break
        if e["type"] == "settlement_founded":
            fields[e["site"]] = set(e["details"].get("field_cells", []))

    def ident(ref):
        return None if ref is None else lore.parse(ref)[1]

    def ancestors(k):
        out = []
        while "people_fled" in peoples[k]:
            k = peoples[k]["people_fled"]
            out.append(k)
        return out

    def descendants(k):
        out = {k}
        for p in peoples:
            if "people_fled" in p and p["people_fled"] in out:
                out.add(p["id"])
        return out

    def keeps(k, cell, year):
        cy, cx = divmod(cell, width)
        for p, by_year in rows.items():
            r = by_year.get(year)
            if r is None or r["abandoned"] or major(p, year) != k:
                continue
            py, px = divmod(sites[p]["cell"], width)
            if np.hypot(py - cy, px - cx) <= KEPT_KM:
                return True
        return False

    covenant = {}
    holy = {}
    for k, src in enumerate(peoples):
        born, hearth = src.get("year", 0), src["founder"]
        cell = sites[hearth]["cell"]
        facts = ground.facts(cell) if ground else None
        live = descendants(k) & living
        want_told = "living" if k in living else ("carried" if live else "lost")
        for kind in ("creation", "origin"):
            m = myths.get(f"k{k}:{kind}")
            where = f"myth k{k}:{kind}"
            if m is None:
                failures.append(f"{where} is missing")
                continue
            parent = None if "people_fled" not in src else f"myth:k{src['people_fled']}:{kind}"
            if (m["people"], m["born"], m["parent"], m["hearth"], m["told"]) != (
                f"people:{k}",
                born,
                parent,
                f"place:{hearth}",
                want_told,
            ):
                failures.append(f"{where} does not match its people")
            if any(c["year"] != born for c in m["changes"]):
                failures.append(f"{where} has a change not dated to its people's birth")
            if parent is not None and not m["changes"] and kind == "origin":
                failures.append(f"{where} has no transformation from its parent")
            for i, e in enumerate(m["episodes"]):
                spec = motifs[e["motif"]]
                if e["part"] != spec["part"] or e["part"] not in vocab["parts"][kind]:
                    failures.append(f"{where} episode {i} is not a {kind} episode")
                if spec["time"] == "before" and e["status"] != "belief":
                    failures.append(f"{where} episode {i} is before year 0 but not belief")
                if (
                    e["deity"] is not None
                    and figures.get(ident(e["deity"]), {}).get("role") != "deity"
                ):
                    failures.append(f"{where} episode {i} names no deity")
                need = spec["requires"]
                if e["anchor"] is None and e["part"] == "beginning" and facts is not None:
                    if need and not any(facts.get(f) for f in need):
                        failures.append(f"{where} episode {i} {e['motif']} needs {need}")
                if e["anchor"] is None or ground is None:
                    continue
                a = e["anchor"]
                at = a["y"] * width + a["x"]
                # A beginning a daughter remembers holds in the earlier homeland it names.
                home_cell, home_facts, home_site = cell, facts, hearth
                if "homeland" in a:
                    r = ident(a["homeland"])
                    if e["part"] != "beginning" or r not in ancestors(k):
                        failures.append(f"{where} episode {i} remembers no ancestor's homeland")
                        continue
                    home_site = peoples[r]["founder"]
                    home_cell = sites[home_site]["cell"]
                    home_facts = ground.facts(home_cell)
                if not ground.anchor_ok(a["feature"], at, home_cell, fields.get(home_site, set())):
                    failures.append(f"{where} episode {i} anchor {a['feature']} does not hold")
                have = dict(home_facts, fishing=a["feature"] == "water")
                if need and not any(have.get(f) for f in need):
                    failures.append(f"{where} episode {i} {e['motif']} needs {need}")
                if (spec["anchor"] or "").endswith("?") and not home_facts["high"]:
                    failures.append(f"{where} episode {i} binds a peak in a homeland not high")
                if e["entity"] is not None:
                    n = entities.get(ident(e["entity"]))
                    if n is None or n["kind"] not in HOLY_KINDS:
                        failures.append(f"{where} episode {i} hallows no holy place")
                        continue
                    v = n["values"]
                    if (v["x"], v["y"], n["roles"]["people"]) != (a["x"], a["y"], f"people:{k}"):
                        failures.append(f"{n['id']} is not where its episode is")
                    if v["kept"] != keeps(k, at, told_in):
                        failures.append(f"{n['id']} kept is wrong")
                    if n["kind"] == "creation_place" and "homeland" not in a:
                        holy[k] = at
            if kind == "origin":
                cov = [e for e in m["episodes"] if e["motif"] == "covenant"]
                if len(cov) != 1:
                    failures.append(f"{where} has no single covenant")
                else:
                    covenant[k] = (cov[0]["values"]["promise"], cov[0]["values"]["duty"])
            for d in m["deities"]:
                f = figures.get(ident(d["figure"]))
                if f is None or f["role"] != "deity" or f["people"] != f"people:{k}":
                    failures.append(f"{where} deity {d['figure']} is not its people's")

    # Deity names: formed from sounds, aged with each people's language, cognate in daughters.
    languages = {}

    def language(k):
        if k not in languages:
            src = peoples[k]
            parent = language(src["people_fled"]) if "people_fled" in src else None
            languages[k] = Language(record["seed"], k, src.get("year", 0), parent)
        return languages[k]

    founding_names = []
    for s in slots.values():
        if s["kind"] != "deity_name":
            continue
        k = ident(s["roles"]["people"])
        lang, v = language(k), s["values"]
        sounds = tuple(v["formed_sounds"])
        if v["formed_as"] != lang.sounds.spell(sounds):
            failures.append(f"{s['id']} was not formed from its sounds")
        if s["value"] != lang.sounds.spell(evolve(lang.chain(told_in), sounds)):
            failures.append(f"{s['id']} has not aged with its people's language")
        cognate = s["roles"].get("cognate_of")
        if "people_fled" in peoples[k]:
            parent = slots.get(cognate.removeprefix("slot:")) if cognate else None
            if parent is None or parent["values"]["formed_sounds"] != v["formed_sounds"]:
                failures.append(f"{s['id']} is not cognate with its parent's deity")
        else:
            founding_names.append(s["value"].lower())
    if len(set(founding_names)) < len(founding_names):
        failures.append("two founding deities share a name")

    # The claims myths make, judged from the history.
    losses = defaultdict(list)
    for e in record["events"]:
        if e["type"] == "population_loss":
            losses[e["year"]].append(e)
    plague_years = sorted(w["year"] for w in record.get("disease", {}).get("plague_waves", []))

    def broken(k, promise, born, hearth):
        """The year the promise broke, else None."""
        if promise == "no_conqueror":
            return next(
                (
                    y
                    for y in sorted(rows[hearth])
                    if y >= born and rows[hearth][y].get("polity", hearth) != hearth
                ),
                None,
            )
        hy, hx = divmod(sites[hearth]["cell"], width)
        for y in sorted(losses):
            if y < born:
                continue
            for e in losses[y]:
                if promise == "no_hunger" and e["details"]["deprivation_losses"] > 0.5:
                    ey, ex = divmod(sites[e["site"]]["cell"], width)
                    if np.hypot(ey - hy, ex - hx) <= HOMELAND_KM:
                        return y
                if (
                    promise == "no_sickness"
                    and y in plague_years
                    and e["site"] == hearth
                    and e["details"]["disease_losses"] > 0
                ):
                    return y
        return None

    def lapsed(k, duty, born, year, hearth):
        """How the people's own record shows the duty lapsed before year (design 52d), or None."""
        years = [y for y in sorted(rows[hearth]) if born <= y < year]
        own = rows[hearth]
        if duty == "keep_holy_place":
            if k in holy and any(not keeps(k, holy[k], y) for y in years):
                return "holy_unkept"
            return None
        if duty == "keep_hearth":
            if any(own[y]["abandoned"] for y in years):
                return "abandoned"
            if any(
                own[y]["households"] < max(own[x]["households"] for x in years if x <= y) / 2
                for y in years
            ):
                return "dwindled"
            for before, y in zip(years, years[1:], strict=False):
                for p, by_year in rows.items():
                    was, now = by_year.get(before), by_year.get(y)
                    if was and now and not was["abandoned"] and now["abandoned"]:
                        if major(p, before) == k:
                            return "place_abandoned"
            return None
        if any(own[y].get("polity", hearth) != hearth for y in years):
            return "hearth_ruled"
        hy, hx = divmod(sites[hearth]["cell"], width)
        found = None
        for y in years:
            for p, by_year in rows.items():
                r = by_year.get(y)
                if r is None or r["abandoned"] or major(p, y) != k:
                    continue
                capital = r.get("polity", p)
                if capital == p or major(capital, y) == k:
                    continue
                py, px = divmod(sites[p]["cell"], width)
                if np.hypot(py - hy, px - hx) <= HOMELAND_KM:
                    return "homeland_ruled"
                found = "place_ruled"
        return found

    for c in lore.data["claims"]:
        if c["predicate"] not in MYTH_PREDICATES:
            continue
        a = plain_values(lore, c)
        k, hearth = a["people"], a["place"]
        src = peoples[k]
        born = src.get("year", 0)
        if c["speaker"] != f"people:{k}" or hearth != src["founder"]:
            continue
        if c["predicate"] == "here_from_the_first":
            wants[c["id"]] = "true" if "people_fled" not in src else "false"
            continue
        if covenant.get(k) != (a["promise"], a["duty"]):
            continue
        year = broken(k, a["promise"], born, hearth)
        if c["predicate"] == "covenant_kept":
            if a["since"] == born:
                wants[c["id"]] = "true" if year is None else "false"
        elif year is not None and a["year"] == year:
            # Design 52b: told only where the record shows the duty lapsed.
            why = lapsed(k, a["duty"], born, year, hearth)
            if why is None:
                failures.append(f"{c['id']} blames a duty the record shows was kept")
            elif a.get("lapse") != why:
                failures.append(
                    f"{c['id']} names lapse {a.get('lapse')}, but the record shows {why}"
                )
            else:
                wants[c["id"]] = "unsupported"
    return failures, wants


def reign_epithets(record):
    """The epithets each reign earned, found again from the record, and how many reigns on the
    world earned each."""
    rulers = recorded(record)
    houses = {h["id"]: h for h in rulers["houses"]}
    last_of = {}
    for r in rulers["reigns"]:
        last_of[r["house"]] = r["id"]
    size = {
        (row["capital"], snap["year"]): row["places"]
        for snap in record["snapshots"]
        for row in snap.get("polities", [])
    }
    earned = defaultdict(set)
    for e in record["events"]:
        d = e["details"]
        if (
            e["type"] == "war"
            and d["annexed"]
            and size.get((e["site"], e["year"] - 10), 0) >= CONQUERED
        ):
            ruling = [
                r
                for r in rulers["reigns"]
                if r["polity"] == d["attacker"]
                and r["start"] <= e["year"]
                and (
                    r["end"] is None
                    or r["end"] > e["year"]
                    or (r["end"] == e["year"] and r["ended"] != "died")
                )
            ]
            if ruling:
                earned[ruling[-1]["id"]].add("the Conqueror")
    for r in rulers["reigns"]:
        if r["began"] == "rebellion":
            earned[r["id"]].add("the Liberator")
            if houses[r["house"]]["founder"] != r["id"]:
                earned[r["id"]].add("the Restorer")
        if (r["end"] or 1500) - r["start"] >= LONG_REIGN:
            earned[r["id"]].add("the Long")
        if r["ended"] in ("conquered", "submitted", "fell") and last_of[r["house"]] == r["id"]:
            earned[r["id"]].add("the Last")
    counts = defaultdict(int)
    for features in earned.values():
        for f in features:
            counts[f] += 1
    return earned, counts


def check_rulers(record, lore):
    """Every ruler, house and realm the lore names is named once: a ruler with the rarest
    epithet its reign earned, houses and realms uniquely, and no realm like a place."""
    failures = []
    slots = {s["id"]: s for s in lore.data["slots"]}
    earned, counts = reign_epithets(record)
    for r in lore.data.get("rulers", []):
        slot = slots.get(r["name"].removeprefix("slot:"))
        if slot is None or slot["roles"]["ruler"] != f"ruler:{r['id']}":
            failures.append(f"ruler {r['id']} is not named")
            continue
        want = sorted(earned[r["id"]], key=lambda f: (counts[f], EPITHETS.index(f)))
        epithet = slot["values"]["epithet"]
        if slot["values"]["features"] != want or epithet != (want[0] if want else None):
            failures.append(f"ruler {r['id']} epithet {epithet} differs from its reign")
        elif epithet is not None and not slot["value"].endswith(" " + epithet):
            failures.append(f"ruler {r['id']} name does not carry its epithet")
    for h in lore.data.get("houses", []):
        slot = slots.get(h["name"].removeprefix("slot:"))
        if slot is None or slot["roles"]["house"] != f"house:{h['id']}":
            failures.append(f"house {h['id']} is not named")
    places = {s["value"].lower() for s in slots.values() if s["kind"] == "place_name"}
    for kind in ("house_name", "realm_name"):
        values = [s["value"].lower() for s in slots.values() if s["kind"] == kind]
        if len(set(values)) < len(values):
            failures.append(f"two {kind}s are the same")
        if kind == "realm_name" and set(values) & places:
            failures.append("a realm shares a place's name")
    for s in slots.values():
        if s["kind"] == "realm_name":
            capital = lore.parse(s["roles"]["capital"])[1]
            if lore.places.get(capital, {}).get("realm") != f"slot:{s['id']}":
                failures.append(f"{s['id']} is not its capital's realm")
    return failures


def check_names(record, lore, rows, major):
    """Every place and people is named; places, peoples and famines never share a name; a
    place is named in its founding people's language in its founding year, and ages with that
    language until another people holds it or it is abandoned; a famine is named for its
    worst-hit place; and each word a history gave a language refers to the event that gave it,
    in that event's year, and to the people it was borrowed from."""
    failures = []
    slots = {s["id"]: s for s in lore.data["slots"]}
    named = {}
    for kind, digests, history in (
        ("place", lore.places, record["sites"]),
        ("people", lore.peoples, record["peoples"]),
    ):
        missing = [h["id"] for h in history if h["id"] not in digests]
        if missing:
            failures.append(f"{len(missing)} {kind}s unnamed, such as {missing[0]}")
        for ident, digest in digests.items():
            named[f"{kind}:{ident}"] = slots[digest["name"].removeprefix("slot:")]
    for site in record["sites"]:
        years = [site["founded"], *sorted(rows[site["id"]])]
        founders = next((p for y in years if (p := major(site["id"], y)) is not None), None)
        want = None if founders is None else f"people:{founders}"
        slot = named.get(f"place:{site['id']}")
        if slot is not None and slot["roles"]["people"] != want:
            failures.append(f"place {site['id']} is not named in its founding people's language")
        if slot is not None:
            until, told = slot["values"]["aged_until"], lore.settings["told_in"]
            r = rows[site["id"]].get(until)
            held = r is not None and not r["abandoned"] and major(site["id"], until) == founders
            if slot["values"]["formed_in"] != site["founded"] or until < site["founded"]:
                failures.append(f"place {site['id']} name is not formed at its founding")
            elif until < told and held:
                failures.append(f"place {site['id']} name stopped ageing while still held")
        meaning = set(slot["values"].get("meaning", [])) - {None} if slot else set()
        if meaning - set(lore.vocabulary["words"]):
            failures.append(f"place {site['id']} name uses words the vocabulary lacks")
    for kind in ("place_name", "people_name", "famine_name"):
        values = [lore.text(f"slot:{k}").lower() for k, s in slots.items() if s["kind"] == kind]
        if len(set(values)) < len(values):
            failures.append(f"two {kind}s are the same")
    for s in slots.values():
        if s["kind"] == "famine_name":
            famine = lore.get(s["roles"]["situation"])
            worst = famine["roles"]["worst"]
            if (
                s["roles"]["place"] != worst
                or s["value"] is not None
                or s["values"].get("pattern") != "{epithet} of {place}"
            ):
                failures.append(f"{s['id']} is not named for its worst-hit place")
    events = {e["id"]: e for e in record["events"]}
    for k, digest in lore.peoples.items():
        language = digest["language"]
        for meaning, entry in language.get("dictionary", {}).items():
            where = f"people {k} word {meaning}"
            if entry["since"] < language["born"]:
                failures.append(f"{where} is older than its language")
            if "event" in entry:
                e = events.get(lore.parse(entry["event"])[1])
                if e is None or e["year"] != entry["since"]:
                    failures.append(f"{where} does not match its event")
            if entry["origin"] == "borrowed":
                _, source = lore.parse(entry["from"])
                if source == k or source >= len(record["peoples"]):
                    failures.append(f"{where} is borrowed from no other people")
    return failures


def trade_network(record):
    """The largest set of living places joined by routes that carried goods in the last census,
    by households, its households, and all living households."""
    snap = record["snapshots"][-1]
    households = {r["id"]: r["households"] for r in snap["sites"] if not r["abandoned"]}
    links = defaultdict(set)
    for r in snap.get("routes", []):
        carried = sum(r.get(k, 0.0) for k in ("food", "ore", "fuel", "metal"))
        if r["from"] in households and r["to"] in households and carried > 0:
            links[r["from"]].add(r["to"])
            links[r["to"]].add(r["from"])
    seen, groups = set(), []
    for start in sorted(households):
        if start in seen:
            continue
        group, todo = [], [start]
        seen.add(start)
        while todo:
            p = todo.pop()
            group.append(p)
            for q in links[p] - seen:
                seen.add(q)
                todo.append(q)
        groups.append(sorted(group))
    best = max(groups, key=lambda g: (sum(households[p] for p in g), -g[0]))
    best = best if len(best) > 1 else []
    return best, sum(households[p] for p in best), sum(households.values())


HEAD_ORDER = (
    "mountain",
    "sea",
    "lake",
    "river",
    "marsh",
    "hill",
    "wood",
    "hold",
    "well",
    "field",
    "town",
)


def check_common(record, lore, rows):
    """Common names (library 6): the network and the people Common grew from, read again from
    the history; every place, house, realm, deity and famine has one Common slot; a calque is
    made only of a name still transparent to its holders, from the file's English words in
    English order; kept names are the native ones; and calqued place names do not repeat."""
    from worldwright.lore.language import Language

    failures = []
    c = lore.data["common"]
    told = lore.settings["told_in"]
    best, held, living = trade_network(record)
    share = held / living if living else 0.0
    by_people = defaultdict(float)
    for p in best:
        r = rows[p][told]
        if "identity" in r:
            by_people[int(np.argmax(r["identity"]))] += r["households"]
    source = None
    if by_people and share >= c["min_share"]:
        source = max(by_people, key=lambda k: (by_people[k], -k))
    if c["based_on"] != (None if source is None else f"people:{source}"):
        failures.append(f"Common is based on {c['based_on']}, the history gives {source}")
    want = [f"place:{p}" for p in best] if source is not None else []
    if c["network"] != want:
        failures.append("Common's network differs from the history's")
    if source is not None:
        members = set(best)

        def people_then(place, year):
            for y in sorted((y for y in rows[place] if y <= year), reverse=True):
                if "identity" in rows[place][y]:
                    return int(np.argmax(rows[place][y]["identity"]))
            return None

        since = next(
            (
                e["year"]
                for e in record["events"]
                if e["type"] in ("market_opened", "city_emerged")
                and e.get("site") in members
                and people_then(e["site"], e["year"]) == source
            ),
            0,
        )
        if c["since"] != since:
            failures.append(f"Common's year {c['since']} is not {since}")

    peoples = record["peoples"]
    languages = {}

    def language(k):
        if k not in languages:
            src = peoples[k] if k is not None else {}
            parent = language(src["people_fled"]) if "people_fled" in src else None
            key = "unknown" if k is None else k
            languages[k] = Language(record["seed"], key, src.get("year", 0), parent)
        return languages[k]

    def transparent(slot):
        meaning = slot["values"].get("meaning") or []
        if not meaning or None in meaning:
            return False
        k = lore.parse(slot["roles"]["people"])[1] if slot["roles"].get("people") else None
        lang = language(k)
        words = [lang.word(("~" + m) if m in ("plural",) else m, told) for m in meaning]
        if any(w is None for w in words):
            return False
        if slot["kind"] == "house_name":
            stem = lang.join([lang.word(m, told) for m in meaning if m != "plural"])
            if stem is None:
                return False
            parts = lang.grammar.derive("plural", stem)
            form = lang.join([lang.word(p, told) if isinstance(p, str) else p for p in parts])
        else:
            form = lang.join(words)
        return form is not None and lang.sounds.spell(form).lower() == slot["value"].lower()

    slots = {f"slot:{s['id']}": s for s in lore.data["slots"]}
    common_of = defaultdict(list)
    for s in slots.values():
        if s["kind"] == "common_name":
            common_of[s["roles"]["of"]].append(s)
    table = c["words"]
    place_common, calques = {}, []
    for key, s in slots.items():
        if s["kind"] in ("place_name", "house_name", "realm_name", "deity_name", "famine_name"):
            if len(common_of[key]) != 1:
                failures.append(f"{key} has {len(common_of[key])} Common names")
                continue
            if s["kind"] == "place_name":
                place_common[s["roles"]["place"]] = lore.text(f"slot:{common_of[key][0]['id']}")
    for key, s in slots.items():
        if s["kind"] not in ("place_name", "house_name") or len(common_of[key]) != 1:
            continue
        cs, v = common_of[key][0], common_of[key][0]["values"]
        if s["kind"] == "place_name":
            pid = lore.parse(s["roles"]["place"])[1]
            held = s["values"]["aged_until"] == told and lore.places[pid]["living"]
            clear = held and s["roles"].get("people") is not None and transparent(s)
        else:
            clear = transparent(s)
        if v["how"] == "kept":
            if cs["value"] is not None or v.get("pattern") != "{of}":
                failures.append(f"{cs['id']} keeps a name that is not the native one")
            if clear and v["fallback"] != "kept":
                failures.append(f"{cs['id']} keeps a transparent name")
            continue
        if v["how"] == "partial":
            pid = lore.parse(s["roles"]["place"])[1] if s["kind"] == "place_name" else None
            meaning = s["values"].get("meaning") or []
            heads = [m for m in meaning if m in HEAD_ORDER and m != "town"]
            if (
                pid is None
                or not lore.places[pid]["living"]
                or not heads
                or v["words"][0] not in table["places"][heads[0]]
                or cs["value"] is not None
                or v.get("pattern") != "{of} " + v["words"][0].capitalize()
            ):
                failures.append(f"{cs['id']} does not half-translate its name's feature")
            if clear and v["fallback"] != "partial":
                failures.append(f"{cs['id']} half-translates a transparent name")
            calques.append(place_common[s["roles"]["place"]].lower())
            continue
        if not clear:
            failures.append(f"{cs['id']} calques a name its holders no longer understand")
            continue
        meaning = list(s["values"]["meaning"])
        words = v["words"]
        if s["kind"] == "place_name":
            if v["fallback"] == "qualifier":
                q, words = words[0], words[1:]
                expect = f"{q.capitalize()} " + "".join(words).capitalize()
                if q not in table["places"] and q not in table["extra"]:
                    failures.append(f"{cs['id']} has a qualifier the file lacks")
            else:
                expect = "".join(words).capitalize()
            heads = [m for m in meaning if m in table["places"] and len(meaning) == 2]
            english = sorted(meaning, key=lambda m: (m in HEAD_ORDER, meaning.index(m)))
            if (
                not heads
                or len(words) != len(english)
                or any(w not in table["places"][m] for w, m in zip(words, english, strict=False))
            ):
                failures.append(f"{cs['id']} does not translate its name's meaning")
            if cs["value"] != expect:
                failures.append(f"{cs['id']} is not its words joined")
            calques.append(cs["value"].lower())
        else:
            thing = next(m for m in reversed(meaning) if m in table["houses"])
            quality = [m for m in meaning if m not in (thing, "plural")]
            expect = "the " + " ".join(
                [*(q.capitalize() for q in quality), table["houses"][thing].capitalize()]
            )
            if cs["value"] != expect:
                failures.append(f"{cs['id']} does not translate its house's emblem")
    if len(set(calques)) < len(calques):
        failures.append("two places share a Common name")
    natives = {s["value"].lower() for s in slots.values() if s["kind"] == "place_name"}
    if any(name in natives for name in calques):
        failures.append("a Common place name is another place's native name")
    for key, s in slots.items():
        if len(common_of.get(key, [])) != 1:
            continue
        cs = common_of[key][0]
        pattern = cs["values"].get("pattern") or ""
        if s["kind"] == "realm_name":
            if (
                cs["roles"].get("capital") != s["roles"]["capital"]
                or not pattern.endswith(" of {capital}")
                or not lore.text(f"slot:{cs['id']}").endswith(
                    f" of {place_common[s['roles']['capital']]}"
                )
            ):
                failures.append(f"{cs['id']} is not named for its capital's Common name")
        elif s["kind"] == "deity_name":
            if not pattern.startswith("{of}, the ") or cs["value"] is not None:
                failures.append(f"{cs['id']} does not keep its deity's name")
        elif s["kind"] == "famine_name":
            want = f"{s['values']['epithet']} of {place_common[s['roles']['place']]}"
            if (
                cs["roles"].get("place") != s["roles"]["place"]
                or pattern != s["values"]["epithet"] + " of {place}"
                or lore.text(f"slot:{cs['id']}") != want
            ):
                failures.append(f"{cs['id']} is not named for its worst-hit place in Common")
    return failures


def bad_words(directory):
    """The listed words spelled in a-z, from the repository's lists: short ones and long ones."""
    short, long_ = set(), set()
    for path in sorted(directory.iterdir()):
        if path.name in ("LICENSE", "README.md", "USERS.md", "NOTICE.md") or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            word = plain(line.strip())
            if re.fullmatch("[a-z]+", word):
                (short if len(word) <= 3 else long_).add(word)
    return short, long_


def plain(text):
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch)).lower()


def check_bad_words(lore, directory=None):
    """No name a reader shows, native or Common, spells a listed word: a short entry as a whole
    word or a Common name's part, a long one anywhere in a word."""
    directory = directory or Path(__file__).resolve().parents[1] / "worldwright/lore/badwords"
    short, long_ = bad_words(directory)
    allow = {plain(w) for w in lore.data["common"].get("allow", [])}
    failures = []

    def spelled(text, parts=()):
        words = [w for w in re.split(r"[\s\-]+", plain(text)) if w]
        for w in [*words, *map(plain, parts)]:
            if w not in allow and (w in short or w in long_):
                return w
        for w in words:
            if w in allow:
                continue
            for i in range(len(w)):
                for j in range(i + 4, len(w) + 1):
                    if w[i:j] in long_:
                        return w[i:j]
        return None

    for s in lore.data["slots"]:
        texts = [lore.text(f"slot:{s['id']}"), s["values"].get("formed_as")]
        parts = s["values"].get("words", []) if s["kind"] == "common_name" else []
        for text in texts:
            if text is not None and spelled(text, parts) is not None:
                failures.append(f"{s['id']} spells a listed word")
                break
    return failures


def check(region):
    with gzip.open(region / "history.json.gz", "rt", encoding="utf-8") as saved:
        record = json.load(saved)
    lore = LoreFile(region / FILE)
    failures = check_lore(record, lore)
    if failures:
        raise AssertionError(f"{len(failures)} lore failures, first: {failures[:5]}")
    counts = lore.summary()["counts"]
    print(
        f"Seed {record['seed']} | lore: {counts['situations']} situations, {counts['claims']} claims, "
        f"{counts['places']} places"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", nargs="+", type=Path)
    for path in parser.parse_args().region:
        check(path)
