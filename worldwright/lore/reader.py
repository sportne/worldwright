"""Read a Worldwright lore file (worldwright-lore/1).

Uses only the Python standard library and nothing else from Worldwright, so a downstream tool can
copy this file on its own.

Usage: python reader.py REGION_OR_LORE_FILE [--places N] [--languages] [--myths] [--native]
prints the header, counts and a gazetteer of the N places with the most kinds of lore, and with
--myths each people's myths, from library 5 on. From library 6 a name with a Common form, the
trade speech rendered as English, shows it first and the native name after it; --native shows
native names only. Use --statements with a region to compare sample history facts and lore claims.
"""

import argparse
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

SCHEMA = "worldwright-lore"
MAJOR = 1
SECTIONS = ("situations", "figures", "entities", "customs", "claims", "slots")
# Which field holds a record's kind in each section, and its vocabulary.
KIND_FIELD = {
    "situations": "kind",
    "figures": "role",
    "entities": "kind",
    "customs": "kind",
    "claims": "predicate",
    "slots": "kind",
}
LORE_KIND = {
    "situations": "situation",
    "figures": "figure",
    "entities": "entity",
    "customs": "custom",
    "claims": "claim",
    "slots": "slot",
}


# Stable statement type IDs are distinct from IDs of individual events and claims.
# Keep this catalog in the portable reader. The atlas embeds the same entries.
EVENT_PATTERNS = {
    "settlement_founded.from_origin": "In year {year}, {households} {unit} from {origin} founded {settlement}.",
    "settlement_founded.initial": "In year {year}, {households} {unit} founded {settlement}.",
    "settlement_founded.resettled": "In year {year}, {households} {unit} from {origin} resettled {settlement}.",
    "settlement_abandoned": "{settlement} was abandoned in {year}.",
    "market_opened": "A market opened at {settlement} in {year}.",
    "market_lost": "{settlement} lost its market in {year}.",
    "town_emerged": "{settlement} became a town in {year}.",
    "town_lost": "{settlement} lost its town status in {year}.",
    "city_emerged": "{settlement} became a city in {year}.",
    "city_lost": "{settlement} lost its city status in {year}.",
    "mine_opened": "Mining began at {settlement} in {year}.",
    "mine_closed": "Mining ceased at {settlement} in {year}.",
    "workshop_opened": "Metalworking began at {settlement} in {year}.",
    "workshop_closed": "Metalworking ceased at {settlement} in {year}.",
    "salt_works_opened": "Salt works opened at {settlement} in {year}.",
    "salt_works_closed": "Salt works closed at {settlement} in {year}.",
    "quarry_opened": "Quarrying began at {settlement} in {year}.",
    "quarry_closed": "Quarrying ceased at {settlement} in {year}.",
    "charcoal_burning_began": "Charcoal burning began at {settlement} in {year}.",
    "charcoal_burning_ended": "Charcoal burning ceased at {settlement} in {year}.",
    "well_dug": "A well was dug at {settlement} in {year}.",
    "population_loss": "The population of {settlement} fell in {year}.",
    "population_growth": "The population of {settlement} grew in {year}.",
    "shock_impact": "{settlement} experienced {hazard} in {year}.",
    "inundation": "Floodwaters reached {settlement} in {year}.",
    "migration": "Households moved from {settlement} to {destination} in {year}.",
    "scouting_party": "{settlement} sent out scouts in {year}.",
    "exploring_voyage": "An exploring voyage left {settlement} in {year}.",
    "place_seized": "{raider} seized {settlement} in {year}.",
    "raid.raided": "{raider} raided {settlement} in {year}{revenge}.",
    "raid.repelled": "{settlement} repelled raiders from {raider} in {year}{revenge}.",
    "raid.seized": "Raiders from {raider} seized {settlement} in {year}{revenge}.",
    "raid.fled": "Households fled {settlement} after a raid from {raider} in {year}{revenge}.",
    "feud_settled": "{settlement} settled a feud with {raider} in {year}.",
    "feud_settled.payment": "{settlement} settled a feud with {raider} in {year} for a payment of {paid} in stores.",
    "war.held": "{settlement} held against the polity of {attacker} in {year}.",
    "war.loss": "The polity of {attacker} attacked {settlement} in {year} and took {taken} {unit}.",
    "rebellion.succeeded": "{settlement} broke away from {polity} in {year}.",
    "rebellion.failed": "{settlement} rebelled against {polity} in {year} and failed.",
    "submission": "{settlement} submitted to {overlord} in {year} with {places} {unit}.",
    "territorial_submission": "{settlement} lost {places} {unit} to {overlord} by submission in {year}.",
    "succession_crisis": "A succession crisis struck {settlement} in {year}.",
    "succession_crisis.breakaway": "In {year}, {lost} {unit} broke away during a succession crisis at {settlement}.",
    "ore_found": "Prospectors from {finder} discovered {deposit} in {year}.",
    "ore_exhausted": "{deposit} was worked out in {year}.",
    "deep_workings_opened": "Deeper workings opened at {deposit} in {year}.",
    "crossing_closed": "A crossing on route {route} closed in {year}.",
}
TERMS = {
    "household.one": "household",
    "household.many": "households",
    "place.one": "place",
    "place.many": "places",
    "subordinate.one": "subordinate",
    "subordinate.many": "subordinates",
    "raid.revenge": " in revenge",
    "none": "",
    "status.true": "The recorded history supports this claim.",
    "status.false": "The recorded history contradicts this claim.",
    "status.unsupported": "The recorded history does not establish this claim.",
}


def statement_catalog(vocabulary):
    types = {"event." + key: text for key, text in EVENT_PATTERNS.items()}
    for predicate, spec in vocabulary.get("claims", {}).items():
        types["claim." + predicate] = (
            "In {told_in}, {speaker} claimed that " + spec["gloss"] + ". {assessment}"
        )
    return {"version": 2, "types": types, "terms": TERMS}


def event_statement(event):
    if "id" not in event:
        return None
    kind, details = event["type"], event.get("details", {})
    roles = {}
    if "site" in event:
        roles["settlement"] = f"place:{event['site']}"
    values = {"year": event["year"]}
    terms = {}
    for key in ("raider", "attacker", "polity", "overlord", "finder", "destination", "deposit"):
        if details.get(key) is not None:
            prefix = "deposit" if key == "deposit" else "place"
            roles[key] = f"{prefix}:{details[key]}"
    if kind == "settlement_founded":
        count = details.get("households")
        if count is None:
            return None
        values["households"] = int(count) if int(count) == count else count
        terms["unit"] = "household.one" if count == 1 else "household.many"
        parent = details.get("parent")
        if parent is None:
            kind += ".initial"
        else:
            roles["origin"] = f"place:{parent}"
            kind += ".resettled" if details.get("resettled") else ".from_origin"
    elif kind == "raid":
        kind += "." + details["outcome"]
        terms["revenge"] = "raid.revenge" if details.get("revenge") else "none"
    elif kind == "shock_impact":
        values["hazard"] = " ".join(
            filter(None, (details.get("disease"), details.get("hazard")))
        ).replace("_", " ")
    elif kind == "feud_settled" and details.get("paid"):
        kind += ".payment"
        values["paid"] = format(details["paid"], ".1f")
    elif kind == "war":
        taken = details.get("places_taken", 0)
        kind += ".loss" if taken else ".held"
        if taken:
            values["taken"] = taken
            terms["unit"] = "place.one" if taken == 1 else "place.many"
    elif kind in ("submission", "territorial_submission"):
        values["places"] = details["places"]
        terms["unit"] = "place.one" if details["places"] == 1 else "place.many"
    elif kind == "rebellion":
        kind += ".succeeded" if details["succeeded"] else ".failed"
    elif kind == "succession_crisis" and details.get("broke_away"):
        kind += ".breakaway"
        lost = len(details["broke_away"])
        values["lost"] = lost
        terms["unit"] = "subordinate.one" if lost == 1 else "subordinate.many"
    elif kind == "crossing_closed":
        values["route"] = event["route"]
    if kind not in EVENT_PATTERNS:
        return None
    return {
        "id": "event:" + event["id"],
        "type_id": "event." + kind,
        "roles": roles,
        "values": values,
        "terms": terms,
    }


def claim_statement(claim):
    return {
        "id": "claim:" + claim["id"],
        "type_id": "claim." + claim["predicate"],
        "roles": {**claim["roles"], "speaker": claim["speaker"]},
        "values": {**claim["values"], "told_in": claim["told_in"]},
        "terms": {"assessment": "status." + claim["status"]},
        "basis": claim["basis"],
    }


def statement_collection(history, lore):
    """Index occurrence IDs separately from the catalog of reusable statement types."""
    if lore and history["seed"] != lore.world["seed"]:
        raise ValueError("History and lore must belong to the same world seed.")
    catalog = lore.catalog if lore else statement_catalog({})
    records = {}
    previews = {}
    for event in history["events"]:
        record = event_statement(event)
        if record:
            records[record["id"]] = record
            if record["type_id"] in (
                "event.settlement_founded.initial",
                "event.settlement_founded.from_origin",
            ):
                previews.setdefault(record["type_id"], record["id"])
    if lore:
        for claim in lore.data["claims"]:
            record = claim_statement(claim)
            records[record["id"]] = record
            if claim["predicate"] in ("raid_justified", "raid_unprovoked") and claim["status"] in (
                "unsupported",
                "false",
            ):
                previews.setdefault("disputed", record["id"])
    refs = {
        ref for record in records.values() for ref in record["roles"].values() if ref is not None
    }
    names = {}
    for ref in sorted(refs):
        native = lore.name(ref) if lore else ref.replace(":", " ")
        names[ref] = {"native": native, "common": lore.common(ref) if lore else native}
    return {
        "catalog": catalog,
        "records": records,
        "names": names,
        "preview": list(previews.values()),
    }


def render_statement(catalog, record, say, speaker_name=None):
    words = {**record["values"], **{k: say(v) for k, v in record["roles"].items()}}
    if speaker_name is not None:
        words["speaker"] = speaker_name
    words.update({k: catalog["terms"][v] for k, v in record["terms"].items()})
    return re.sub(r"\{(\w+)\}", lambda m: str(words[m[1]]), catalog["types"][record["type_id"]])


def statement_text(collection, record, mode):
    return render_statement(
        collection["catalog"],
        record,
        lambda ref: collection["names"][ref][mode] if ref else "unknown",
    )


class LoreFile:
    def __init__(self, path):
        path = Path(path)
        if path.is_dir():
            path = path / "lore.json.gz"
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as source:
            self.data = json.load(source)
        name, _, version = self.data.get("schema", "").partition("/")
        if name != SCHEMA or not version.isdigit() or int(version) != MAJOR:
            raise ValueError(f"not a {SCHEMA}/{MAJOR} file: {self.data.get('schema')!r}")
        self.path = path
        self.world = self.data["world"]
        self.library = self.data["library"]
        self.settings = self.data["settings"]
        self.providers = self.data["providers"]
        self.references = self.data["references"]
        self.vocabulary = self.data["vocabulary"]
        self.catalog = statement_catalog(self.vocabulary)
        self.problems = []
        self.records = {}  # lore reference -> record
        for section in SECTIONS:
            for item in self.data[section]:
                ref = f"{LORE_KIND[section]}:{item['id']}"
                if ref in self.records:
                    self.problems.append(f"duplicate {ref}")
                self.records[ref] = item
        self.places = {p["id"]: dict(p, lore=defaultdict(list)) for p in self.data["places"]}
        self.peoples = {p["id"]: p for p in self.data["peoples"]}
        # Rulers and houses the lore names, from library 4 on.
        self.rulers = {r["id"]: r for r in self.data.get("rulers", [])}
        self.houses = {h["id"]: h for h in self.data.get("houses", [])}
        # Myths, from library 5 on: each people's creation and origin myths.
        self.myths = {m["id"]: m for m in self.data.get("myths", [])}
        for mid, m in self.myths.items():
            self.records[f"myth:{mid}"] = m
        # Common names, from library 6 on: the Common slot of each native name slot.
        self.common_section = self.data.get("common")
        self.common_of = {
            s["roles"]["of"]: s for s in self.data["slots"] if s["kind"] == "common_name"
        }
        self.native_only = False
        self._check_and_index()

    # References

    def native_names(self):
        """Bound native proper names for reading a manuscript from this world."""
        return {
            slot["value"]
            for slot in self.data["slots"]
            if slot["kind"].endswith("_name")
            and slot["kind"] != "common_name"
            and slot.get("value")
        }

    def parse(self, ref):
        """Split 'kind:id' at the first colon and type the id from the references table."""
        kind, sep, ident = ref.partition(":")
        if not sep or kind not in self.references:
            raise ValueError(f"bad reference {ref!r}")
        return kind, int(ident) if self.references[kind]["id"] == "int" else ident

    def get(self, ref):
        """The record a lore reference points to, the digest for a place, people, ruler or house,
        else None."""
        kind, ident = self.parse(ref)
        digests = self.digests(kind)
        if digests is not None:
            return digests.get(ident)
        return self.records.get(ref)

    def digests(self, kind):
        return {
            "place": self.places,
            "people": self.peoples,
            "ruler": self.rulers,
            "house": self.houses,
        }.get(kind)

    def name_slot(self, ref):
        """The native name slot of a place, people, ruler, house, figure or famine, else None."""
        kind, ident = self.parse(ref)
        item = self.records.get(ref)
        digest = (self.digests(kind) or {}).get(ident)
        if digest and digest.get("name") in self.records:
            return digest["name"]
        if kind == "slot" and item:
            return ref
        if kind == "figure" and item:
            return item["name"]
        if kind == "situation" and item and "name" in item.get("links", {}):
            return item["links"]["name"]
        return None

    def common(self, ref):
        """A name in Common, the trade speech rendered as English, if it has one, else its native
        name."""
        slot = self.name_slot(ref) if ref is not None else None
        if slot in self.common_of:
            return self.text(f"slot:{self.common_of[slot]['id']}")
        return self.name(ref)

    def text(self, slot):
        """A slot's text: its value, or its pattern filled from what it names. {of} is the native
        slot's text; {place} and {capital} are a place's Common name in a Common slot and its
        native name otherwise."""
        s = self.records[slot]
        if s["value"] is not None:
            return s["value"]
        fields = {k: str(v) for k, v in s["values"].items() if not isinstance(v, list)}
        for role, ref in s["roles"].items():
            if ref is None:
                continue
            if role == "of":
                fields[role] = self.text(ref)
            elif self.parse(ref)[0] == "place":
                fields[role] = self.common(ref) if s["kind"] == "common_name" else self.name(ref)
        return s["values"]["pattern"].format(**fields)

    def display(self, ref):
        """The Common name first and the native name after it when they differ, such as
        'Greenhill (Tzomtzaim)'; the native name alone with --native or when it is kept."""
        native = self.name(ref)
        if self.native_only or ref is None:
            return native
        common = self.common(ref)
        return native if common == native else f"{common} ({native})"

    def speaks_common(self, people):
        """Whether a people has a living place on Common's trade network."""
        c = self.common_section
        if not c or c["based_on"] is None or people is None:
            return False
        return any(self.places[self.parse(p)[1]]["people"] == people for p in c["network"])

    def said_by(self, speaker, ref):
        """A name as a claim's speaker says it: a place of its own people in its own tongue,
        another's in Common if the speaker's people is on the network, else the holder's name."""
        if self.native_only or ref is None:
            return self.name(ref)
        kind, ident = self.parse(speaker)
        people = self.places[ident]["people"] if kind == "place" else ident
        rkind, rident = self.parse(ref)
        if rkind == "place" and self.places.get(rident, {}).get("people") == people:
            return self.name(ref)
        return self.common(ref) if self.speaks_common(people) else self.name(ref)

    def name(self, ref):
        """A native display name: the name slot of a place, people, ruler, house, figure or
        famine, else the kind and id."""
        if ref is None:
            return "unknown"
        kind, ident = self.parse(ref)
        slot = self.name_slot(ref)
        if slot is not None:
            return self.text(slot)
        if kind == "deposit":
            rows, cols = self.world["grid"]
            return f"the deposit at {ident % cols} km E, {ident // cols} km S"
        return f"{kind} {ident}"

    # Records

    def kind_of(self, section, item):
        return item[KIND_FIELD[section]]

    def spec(self, section, item):
        return self.vocabulary[section][self.kind_of(section, item)]

    def refs_of(self, section, item):
        """Every (field, role, reference) in a record, lists flattened."""
        out = []
        groups = ["roles", "links"] if section == "situations" else ["roles"]
        for group in groups:
            for role, value in item.get(group, {}).items():
                for ref in value if isinstance(value, list) else [value]:
                    if ref is not None:
                        out.append((group, role, ref))
        for field in ("situation", "speaker", "name"):
            if isinstance(item.get(field), str):
                out.append((field, field, item[field]))
        for ref in item.get("basis", []):
            out.append(("basis", "basis", ref))
        return out

    def _check_and_index(self):
        modules = self.vocabulary["modules"]
        for section in SECTIONS:
            for item in self.data[section]:
                kind = self.kind_of(section, item)
                if kind not in self.vocabulary[section]:
                    self.problems.append(f"{item['id']}: {kind} not in vocabulary")
                    continue
                spec = self.spec(section, item)
                for group in ("roles", "links"):
                    declared = spec.get(group, {})
                    for role, value in item.get(group, {}).items():
                        want = declared.get(role)
                        if want is None:
                            self.problems.append(f"{item['id']}: undeclared {group} {role}")
                            continue
                        many = want.startswith("[")
                        base = want.strip("[]?")
                        if many != isinstance(value, list):
                            self.problems.append(f"{item['id']}: {role} list mismatch")
                            continue
                        for ref in value if many else [value]:
                            if ref is None:
                                if "?" not in want:
                                    self.problems.append(f"{item['id']}: {role} is empty")
                                continue
                            if self.parse(ref)[0] != base:
                                self.problems.append(f"{item['id']}: {role} is not a {base}")
                if item.get("module") is not None and item["module"] not in modules:
                    self.problems.append(f"{item['id']}: unknown module {item['module']}")
                for _, role, ref in self.refs_of(section, item):
                    kind_, ident = self.parse(ref)
                    if self.references[kind_]["in"] == "lore" and self.get(ref) is None:
                        self.problems.append(f"{item['id']}: {role} {ref} unresolved")
                    if kind_ == "place":
                        place = self.places.get(ident)
                        if place is None:
                            self.problems.append(f"{item['id']}: {ref} not in places")
                        elif section != "slots":
                            place["lore"][section].append(item["id"])
        for i in self.data["identities"]:
            self.places[self.parse(i["place"])[1]]["lore"]["identities"].append(i["identity"])
        for a in self.data["applied"]:
            if a["situation"] not in self.records or a["module"] not in modules:
                self.problems.append(f"bad application {a}")
        for place in self.places.values():
            for section, ids in place["lore"].items():
                place["lore"][section] = sorted(set(ids), key=ids.index)

    # Views

    def figure(self, fid):
        f = self.records[f"figure:{fid}"]
        return dict(f, display=self.name(f"figure:{fid}"))

    def gloss(self, section, item, say=None):
        say = say or self.display
        spec = self.spec(section, item)
        words = {}
        for group in ("roles", "links"):
            for role, value in item.get(group, {}).items():
                if isinstance(value, list):
                    words[role] = (
                        ", ".join(say(r) for r in value)
                        if len(value) <= 3
                        else f"{len(value)} {self.parse(value[0])[0]}s"
                    )
                else:
                    words[role] = say(value)
        for key, value in item.get("values", {}).items():
            if isinstance(value, float):
                value = f"{value:.0%}" if key == "share" else f"{value:.0f}"
            elif isinstance(value, list):
                value = f"{value[0]} to {value[-1]}" if value else "none"
            words[key] = str(value).replace("_", " ")
        text = spec["gloss"]
        for key, value in words.items():
            text = text.replace("{" + key + "}", value)
        return text

    def claim_text(self, item):
        def say(ref):
            return self.said_by(item["speaker"], ref)

        record = claim_statement(item)
        text = render_statement(self.catalog, record, say, self.display(item["speaker"]))
        return text + (" [in living memory]" if item["living_memory"] else "")

    def meaning(self, pid):
        """What a place's name means, such as ' "green hill"', and the form it took when it
        was formed if it has changed since, such as ', named Tzomtzaim in 0'."""
        values = self.records.get(self.places[pid].get("name") or "", {}).get("values", {})
        words = values.get("meaning") or []
        out = ' "' + " ".join(w or "..." for w in words) + '"' if any(words) else ""
        name = self.name(f"place:{pid}")
        if values.get("formed_as") not in (None, name):
            out += f", named {values['formed_as']} in {values['formed_in']}"
        return out

    def language_text(self, k):
        """A people's language: its origin, sound changes, grammar, quality and the words its
        history gave it."""
        p = self.peoples[k]
        lang = p["language"]
        parent = f" from the language of {self.name(lang['parent'])}" if lang["parent"] else ""
        grammar = lang["grammar"]
        lines = [
            f"{self.name(f'people:{k}')} (people {k}), language born {lang['born']}{parent}, "
            f"quality {lang['quality']['score']}",
            "  changes: " + ", ".join(f"{c} ({y})" for y, c in lang["sound_changes"]),
            f"  grammar: {grammar['order']}, "
            + ("modifier before head" if grammar["modifier_first"] else "head before modifier")
            + ", "
            + ", ".join(
                f"{a} " + {"prefix": f"{form}-", "suffix": f"-{form}"}.get(pos, form)
                for a, (pos, form) in grammar["affixes"].items()
            ),
        ]
        for meaning, entry in lang.get("dictionary", {}).items():
            if entry["origin"] in ("coined", "borrowed"):
                how = (
                    "from " + "+".join(entry["parts"])
                    if entry["origin"] == "coined"
                    else "from " + self.name(entry["from"])
                )
                lines.append(
                    f"  {meaning}: {entry['word']}, {entry['origin']} {how} in {entry['since']}"
                )
        return "\n".join(lines)

    def episode_text(self, e):
        """An episode's gloss with its deity and values filled in, and its anchor."""
        text = self.vocabulary["myths"]["motifs"][e["motif"]]["gloss"]
        words = {"deity": self.name(e["deity"]) if e["deity"] else "a god"}
        for key, value in e["values"].items():
            if key == "promise":
                value = self.vocabulary["myths"]["promises"][value]
            elif key == "duty":
                value = self.vocabulary["myths"]["duties"][value]
            elif isinstance(value, str) and ":" in value:
                value = self.name(value)
            words[key] = str(value)
        for key, value in words.items():
            text = text.replace("{" + key + "}", value)
        if e["anchor"]:
            a = e["anchor"]
            where = f" in {self.name(a['homeland'])}'s old homeland" if "homeland" in a else ""
            text += f" [{a['feature']}{where} at {a['x']} km E, {a['y']} km S"
            text += ", a holy place]" if e["entity"] else "]"
        return text + (" (belief)" if e["status"] == "belief" else "")

    def myth_text(self, k):
        """A people's creation and origin myths, its deities and what it inherited."""
        lines = []
        for kind in ("creation", "origin"):
            m = self.myths.get(f"k{k}:{kind}")
            if m is None:
                continue
            parent = ""
            if m["parent"]:
                parent = ", from " + self.name("people:" + m["parent"].split(":")[1][1:])
            lines.append(
                f"{self.name(m['people'])}'s {kind} myth (since {m['born']}{parent}, {m['told']}):"
            )
            for d in m["deities"]:
                spheres = "/".join(d["spheres"])
                chief = ", chief" if d["chief"] else ""
                deity = self.name(d["figure"]) if self.native_only else self.common(d["figure"])
                lines.append(f"  deity {deity}: {spheres}, {d['fate']}{chief}")
            for e in m["episodes"]:
                lines.append(f"  {e['part']}: {self.episode_text(e)}")
            for c in m["changes"]:
                lines.append(f"  change in {c['year']}: {c['change'].replace('_', ' ')}")
        return "\n".join(lines)

    def place_text(self, pid):
        p = self.places[pid]
        state = "living" if p["living"] else "abandoned"
        people = "unknown" if p["people"] is None else self.name(f"people:{p['people']}")
        lines = [
            f"{self.display(f'place:{pid}')}{self.meaning(pid)} (place {pid}, {p['x']} km E, "
            f"{p['y']} km S), "
            f"founded {p['founded']}"
            + (f" from {self.name(p['parent'])}" if p["parent"] else "")
            + f", {state}, people {people}"
            + (f"; {', '.join(p['lore']['identities'])}" if p["lore"]["identities"] else "")
        ]
        if p.get("realm") in self.records:
            realm = self.text(p["realm"])
            common = self.common_of.get(p["realm"])
            if common and not self.native_only:
                realm = f"{self.text('slot:' + common['id'])} ({realm})"
            lines.append(f"  capital of the realm of {realm}")
        for section in ("situations", "entities", "customs"):
            for rid in p["lore"].get(section, []):
                item = self.records[f"{LORE_KIND[section]}:{rid}"]
                lines.append(f"  {LORE_KIND[section]}: {self.gloss(section, item)}")
        for rid in p["lore"].get("claims", []):
            lines.append("  claim: " + self.claim_text(self.records[f"claim:{rid}"]))
        return "\n".join(lines)

    def richest(self, n):
        """The n places with the most kinds of lore, then the most items."""

        def key(pid):
            lore = self.places[pid]["lore"]
            kinds = {
                self.records[f"{LORE_KIND[s]}:{i}"][KIND_FIELD[s]]
                for s in SECTIONS
                for i in lore.get(s, [])
            }
            return (-len(kinds), -sum(map(len, lore.values())), pid)

        return sorted(self.places, key=key)[:n]

    def summary(self):
        return {
            "schema": self.data["schema"],
            "world": self.world,
            "library": self.library,
            "settings": self.settings,
            "counts": {s: len(self.data[s]) for s in SECTIONS}
            | {
                "places": len(self.places),
                "peoples": len(self.peoples),
                "rulers": len(self.rulers),
                "houses": len(self.houses),
                "myths": len(self.myths),
            },
            "problems": len(self.problems),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path)
    parser.add_argument("--places", type=int, default=5)
    parser.add_argument("--languages", action="store_true", help="describe each language")
    parser.add_argument("--myths", action="store_true", help="tell each people's myths")
    parser.add_argument("--native", action="store_true", help="show native names only")
    parser.add_argument(
        "--statements",
        action="store_true",
        help="render sample history and lore statements from a saved region",
    )
    parser.add_argument(
        "--statement", metavar="ID", help="read one event or claim by occurrence ID"
    )
    args = parser.parse_args()
    lore = LoreFile(args.path)
    lore.native_only = args.native
    if args.statements or args.statement:
        path = lore.path.with_name("history.json.gz")
        if not path.is_file():
            parser.error("--statements needs history.json.gz beside the lore file")
        with gzip.open(path, "rt", encoding="utf-8") as source:
            examples = statement_collection(json.load(source), lore)
        if args.statement and args.statement not in examples["records"]:
            parser.error(f"unknown statement occurrence {args.statement!r}")
        for key in [args.statement] if args.statement else examples["preview"]:
            record = examples["records"][key]
            basis = ", ".join(record.get("basis", []))
            label = f"{record['id']} [{record['type_id']}]" + (f" (basis {basis})" if basis else "")
            print(label, statement_text(examples, record, "native" if args.native else "common"))
        return
    print(json.dumps(lore.summary(), indent=1))
    for problem in lore.problems[:20]:
        print("problem:", problem)
    for k in sorted(lore.peoples) if args.languages else []:
        print()
        print(lore.language_text(k))
    for k in sorted(lore.peoples) if args.myths else []:
        print()
        print(lore.myth_text(k))
    for pid in lore.richest(args.places):
        print()
        print(lore.place_text(pid))


if __name__ == "__main__":
    main()
