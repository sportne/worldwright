import ast
import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
from check_lore import check_bad_words, check_lore

from worldwright.history.rulers import compact
from worldwright.lore import common, document, language, myth, names, offensive, reader
from worldwright.lore.modules import FEATURE_NAMES, GENERIC_NAMES, ORDINALS, build
from worldwright.lore.reader import LoreFile
from worldwright.lore.sift import TOLD_IN, World, seeded

HEADER = {"generator": "test", "seed": 7, "climate": "temperate"}
YEARS = [0, 10, 20, 1490, 1500]


def row(place, households, people, abandoned=False, **roles):
    identity = [0.0, 0.0, 0.0]
    identity[people] = 1.0
    return {
        "id": place,
        "households": households,
        "stocks": 1.0,
        "abandoned": abandoned,
        "identity": identity,
        **roles,
    }


def small_history():
    """A mother place with three daughters, one driven out by a raid to a refuge that lives on
    as a people of its own, and an ore find by a living daughter."""
    sites = [
        {"id": 0, "cell": 0, "founded": 0, "parent": None, "kind": "open"},
        {"id": 1, "cell": 1, "founded": 10, "parent": 0, "kind": "open"},
        {"id": 2, "cell": 2, "founded": 10, "parent": 0, "kind": "open"},
        {"id": 3, "cell": 3, "founded": 10, "parent": 0, "kind": "open"},
        {"id": 4, "cell": 4, "founded": 20, "parent": 3, "kind": "open", "marginal": True},
        {"id": 50, "cell": 50, "founded": 0, "parent": None, "kind": "open"},
    ]
    snapshots = []
    for year in YEARS:
        rows = [row(0, 40, 0), row(50, 30, 1)]
        if year >= 10:
            rows += [row(1, 20, 0, mine=year < 1490), row(2, 15, 0)]
            rows.append(row(3, 12, 0, abandoned=year >= 20))
        if year >= 20:
            rows.append(row(4, 9, 2))
        snapshots.append({"year": year, "sites": rows})
    raid = {
        "raider": 50,
        "outcome": "fled",
        "refuge": 4,
        "feud": 1,
        "killed": 2.0,
        "revenge": False,
    }
    return {
        "schema": 3,
        "seed": 7,
        "sites": sites,
        "snapshots": snapshots,
        "peoples": [
            {"id": 0, "founder": 0},
            {"id": 1, "founder": 50},
            {"id": 2, "founder": 4, "year": 20, "fled_from": 3, "people_fled": 0},
        ],
        "events": [
            {"id": "e1", "year": 20, "site": 3, "type": "raid", "details": raid},
            {
                "id": "e2",
                "year": 20,
                "site": 1,
                "type": "ore_found",
                "details": {"deposit": 5, "finder": 1, "mineral": "copper", "stock": 50.0},
            },
            {"id": "e3", "year": 20, "site": 3, "type": "settlement_abandoned", "details": {}},
        ],
        "geography": {
            "shape": [100, 100],
            "deposits": [{"cell": 5, "mineral": "copper", "stock": 50.0, "hidden": False}],
            "shocks": [],
        },
    }


def saved(history, folder):
    path = Path(folder) / document.FILE
    document.save(path, document.regional_lore(history, HEADER))
    return path


class LoreFileTests(unittest.TestCase):
    def test_lore_reads_back_and_agrees_with_its_history(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        self.assertEqual(lore.problems, [])
        kinds = {s["kind"] for s in lore.data["situations"]}
        self.assertTrue(
            {"refuge_origin", "founding_lineage", "lost_village", "ore_finding"} <= kinds
        )
        self.assertEqual(check_lore(history, lore), [])
        refuge = lore.places[4]["lore"]
        self.assertIn("refugee_community", refuge["identities"])
        unprovoked = next(c for c in lore.data["claims"] if c["predicate"] == "raid_unprovoked")
        self.assertEqual((unprovoked["speaker"], unprovoked["status"]), ("place:4", "true"))

    def test_a_gone_refuge_s_claim_passes_to_a_living_people_or_is_forgotten(self):
        history = small_history()
        last = history["snapshots"][-1]["sites"]
        next(r for r in last if r["id"] == 4)["abandoned"] = True
        # The refuge's own people still lives at another place.
        history["sites"].append({"id": 6, "cell": 6, "founded": 20, "parent": 0, "kind": "open"})
        for snap in history["snapshots"][2:]:
            snap["sites"].append(row(6, 8, 2))
        self.assertEqual(self.unprovoked_speakers(history), ["people:2"])
        # With the refuge's people gone, the people it fled from carries the claim.
        history["sites"].pop()
        for snap in history["snapshots"][2:]:
            snap["sites"].pop()
        self.assertEqual(self.unprovoked_speakers(history), ["people:0"])
        # With no people recorded for the home either, nobody tells it.
        del next(r for r in history["snapshots"][1]["sites"] if r["id"] == 3)["identity"]
        self.assertEqual(self.unprovoked_speakers(history), [])

    def unprovoked_speakers(self, history):
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        self.assertEqual(check_lore(history, lore), [])
        return [c["speaker"] for c in lore.data["claims"] if c["predicate"] == "raid_unprovoked"]

    def test_the_checker_rejects_a_claim_nobody_living_tells(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        claim = lore.data["claims"][0]
        for speaker, failure in ((None, "has no speaker"), ("people:9", "no living place holds")):
            claim["speaker"] = speaker
            self.assertTrue(any(failure in f for f in check_lore(history, lore)), speaker)

    def test_a_lineage_is_recorded_once_and_not_claimed_by_every_daughter(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        (lineage,) = [s for s in lore.data["situations"] if s["kind"] == "founding_lineage"]
        self.assertEqual(lineage["roles"]["daughters"], ["place:1", "place:2"])
        self.assertEqual(
            [c for c in lore.data["claims"] if c["situation"] == "situation:" + lineage["id"]], []
        )
        mother = lore.name("place:0")
        self.assertNotEqual(mother, "place 0")
        self.assertIn(f"founded 10 from {mother},", lore.place_text(1))

    def test_a_reigning_house_claims_its_line_and_the_checker_judges_it(self):
        history = small_history()
        spans = [(0, 10, "founded"), (10, 20, "heir"), (20, 1490, "heir"), (1490, 1500, "heir")]
        spans.append((1500, None, "heir"))
        reigns = [
            {
                "id": f"r{k + 1}",
                "polity": 0,
                "house": "h1",
                "start": start,
                "end": end,
                "began": began,
                "ended": None if end is None else "died",
                "predecessor": f"r{k}" if k else None,
                "start_event": None,
                "end_event": None,
            }
            for k, (start, end, began) in enumerate(spans)
        ]
        history["rulers"] = compact(reigns)
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        self.assertEqual((lore.problems, check_lore(history, lore)), ([], []))
        told = {
            c["predicate"]: c["status"] for c in lore.data["claims"] if c["speaker"] == "place:0"
        }
        self.assertEqual(
            told, {"unbroken_line": "true", "ruled_since": "true", "never_conquered": "true"}
        )
        self.assertEqual((len(lore.rulers), list(lore.houses)), (5, ["h1"]))
        self.assertIn("realm", lore.places[0])
        # A gap with no reign keeps the line; a conquest breaks it, and the checker catches the
        # claim.
        history["rulers"]["reigns"][2] |= {"ended": "diminished", "end": 30}
        self.assertFalse(any("unbroken_line" in f for f in check_lore(history, lore)))
        history["rulers"]["reigns"][2] |= {"ended": "conquered"}
        self.assertTrue(any("unbroken_line marked true" in f for f in check_lore(history, lore)))

    def test_the_same_history_gives_the_same_bytes(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first = saved(small_history(), a).read_bytes()
            self.assertEqual(first, saved(small_history(), b).read_bytes())

    def test_the_checker_rejects_a_claim_the_history_contradicts(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        for claim in lore.data["claims"]:
            original = claim["status"]
            claim["status"] = "false" if original != "false" else "true"
            failures = check_lore(history, lore)
            self.assertTrue(any(f.startswith(claim["id"] + " ") for f in failures), claim)
            claim["status"] = original

    def test_the_writer_refuses_fields_the_vocabulary_does_not_declare(self):
        history = small_history()
        built = build(copy.deepcopy(history))
        built["situations"][0]["mood"] = "grim"
        with self.assertRaisesRegex(ValueError, "undeclared key mood"):
            document.document(history, HEADER, built)

    def test_statement_examples_keep_sources_and_swap_only_names(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        for year, site, parent, count in [(0, 0, None, 12), (10, 1, 0, 1.0), (20, 2, 1, 3)]:
            history["events"].append(
                {
                    "id": f"found{site}",
                    "type": "settlement_founded",
                    "year": year,
                    "site": site,
                    "details": {"households": count, "parent": parent},
                }
            )
        examples = reader.statement_collection(history, lore)
        cohort, daughter, disputed = [examples["records"][key] for key in examples["preview"]]
        self.assertEqual(daughter["type_id"], "event.settlement_founded.from_origin")
        self.assertEqual(daughter["id"], "event:found1")
        second = examples["records"]["event:found2"]
        self.assertEqual(second["type_id"], daughter["type_id"])
        self.assertEqual(second["roles"]["origin"], daughter["roles"]["settlement"])
        self.assertIn(daughter["type_id"], examples["catalog"]["types"])
        self.assertEqual(cohort["roles"], {"settlement": "place:0"})
        self.assertEqual(daughter["roles"], {"settlement": "place:1", "origin": "place:0"})
        examples["names"]["place:0"] = {"common": "Oldlake", "native": "Wonokrai"}
        self.assertIn(
            "12 households founded Oldlake", reader.statement_text(examples, cohort, "common")
        )
        self.assertIn(
            "1 household from Wonokrai", reader.statement_text(examples, daughter, "native")
        )
        source = lore.get(disputed["id"])
        self.assertEqual(disputed["basis"], source["basis"])
        self.assertEqual(disputed["roles"]["speaker"], source["speaker"])
        self.assertEqual(disputed["terms"]["assessment"], "status." + source["status"])
        self.assertIn("claimed", reader.statement_text(examples, disputed, "common"))

    def test_the_reader_needs_only_the_standard_library(self):
        tree = ast.parse(Path(reader.__file__).read_text(encoding="utf-8"))
        modules = {
            alias.name.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {
            node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        }
        self.assertLessEqual(modules, {"argparse", "collections", "gzip", "json", "pathlib", "re"})


class NameTests(unittest.TestCase):
    def test_redrawing_names_changes_only_names(self):
        history = small_history()
        before = copy.deepcopy(history)
        first = document.document(history, HEADER, build(history))
        second = document.document(history, HEADER, build(history, generation=1))
        self.assertEqual(history, before)
        changed = 0
        for a, b in zip(first["slots"], second["slots"], strict=True):
            changed += a["value"] != b["value"]
            for slot in (a, b):
                slot["value"] = slot["generation"] = None
                for key in (
                    "epithet",
                    "meaning",
                    "formed_as",
                    "how",
                    "words",
                    "fallback",
                    "pattern",
                ):
                    slot["values"].pop(key, None)
        self.assertGreater(changed, len(first["slots"]) // 2)
        for doc in (first, second):
            doc["filter"].pop("rejected")  # which names spelled a listed word
        self.assertEqual(first, second)

    def test_every_place_and_people_is_named_and_place_names_are_unique(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        self.assertEqual(set(lore.places), {s["id"] for s in history["sites"]})
        self.assertEqual(set(lore.peoples), {0, 1, 2})
        place_names = [s for s in lore.data["slots"] if s["kind"] == "place_name"]
        place_names[1]["value"] = place_names[0]["value"].upper()
        self.assertIn("two place_names are the same", check_lore(history, lore))

    def test_a_place_name_tells_only_what_is_true_of_the_place(self):
        history = small_history()
        shape = history["geography"]["shape"]
        layers = {
            key: np.zeros(shape, dtype=kind)
            for key, kind in (
                ("elevation_m", float),
                ("ocean", bool),
                ("contributing_km2", float),
                ("biome_id", np.uint8),
                ("temperature_c", float),
                ("moisture_ratio", float),
            )
        }
        layers["lake_id"] = np.full(shape, -1)
        layers["temperature_c"][:] = 10.0
        layers["ocean"][2, 0] = True  # 2 km south of places 0, 1 and 2
        layers["elevation_m"][0, 50] = 1300.0  # place 50 stands on a peak
        facts = names.place_facts(World(history), names.ground(layers))
        self.assertEqual(facts[50][0][0], "mountain")
        self.assertIn("high", facts[50][1])
        self.assertIn("sea", facts[0][0])
        self.assertNotIn("sea", facts[4][0])
        self.assertIn("hold", facts[4][0])  # the refuge raiders drove its people to
        self.assertIn("old", facts[0][1])
        self.assertIn("copper", facts[1][1])  # the known deposit lies 4 km away
        bare = names.place_facts(World(history), None)
        self.assertEqual(bare[50], (["town"], ["old"]))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "layers.npz"
            np.savez_compressed(path, **layers)
            doc = document.regional_lore(history, HEADER, path)
        words = doc["peoples"][0]["language"]["words"]
        for slot in doc["slots"]:
            if slot["kind"] == "place_name":
                self.assertLessEqual(set(slot["values"]["meaning"]) - {None}, set(names.MEANINGS))
        self.assertEqual(set(words), set(names.MEANINGS))
        self.assertEqual(doc["world"]["layers"]["file"], "layers.npz")

    def test_one_language_has_names_for_a_crowded_world(self):
        history = small_history()
        history["seed"] = 15
        drawer = names.Names(World(history))
        taken = set()
        for k in range(1500):
            name = drawer.draw(
                0,
                lambda lang, rng, long: names.place_name(lang, rng, 0, (["town"], []), long),
                f"p{k}",
                0,
                (4, 11),
                taken,
            )
            taken.add(name[0].lower())
        self.assertEqual(len(taken), 1500)

    def test_a_refuge_people_speaks_a_daughter_of_the_language_it_fled_from(self):
        tongues = language.Tongues(World(small_history()))
        parent, daughter = tongues.of(0), tongues.of(2)
        self.assertIs(daughter.parent, parent)
        self.assertEqual(daughter.born, 20)
        self.assertTrue(all(year > 20 for year, _ in daughter.changes))
        own = daughter.changes_between(20, TOLD_IN)
        for r in language.ROOTS:
            self.assertEqual(daughter.word(r, 20), parent.word(r, 20))
            self.assertEqual(daughter.word(r), language.evolve(own, parent.word(r, 20)))
        self.assertNotEqual(own, parent.changes_between(20, TOLD_IN))
        self.assertIsNone(tongues.of(1).parent)

    def test_the_older_the_split_the_fewer_words_are_shared(self):
        shared = {200: 0, 1200: 0}
        for seed in range(5):
            parent = language.Language(seed, "a", 0)
            for born in shared:
                daughter = language.Language(seed, f"b{born}", born, parent)
                shared[born] += sum(daughter.word(m) == parent.word(m) for m in language.CORE_WORDS)
        self.assertLess(shared[200], shared[1200])

    def test_the_three_parts_are_drawn_apart(self):
        sounds = language.Sounds(seeded(1, "sounds"))
        words = language.vocabulary(seeded(1, "vocabulary"), sounds)
        for g in range(3):
            language.Grammar(seeded(g, "grammar"), sounds)
            self.assertEqual(language.vocabulary(seeded(1, "vocabulary"), sounds), words)
        grammars = {language.Grammar(seeded(g, "grammar"), sounds).modifier_first for g in range(9)}
        self.assertEqual(grammars, {True, False})

    def test_a_name_ages_with_its_language_and_then_stays(self):
        lang = language.Language(3, "a", 0)
        mid = lang.changes[1][0]
        for r in language.ROOTS[:10]:
            formed = lang.word(r, 0)
            self.assertEqual(
                lang.word(r), language.evolve(lang.changes_between(0, TOLD_IN), formed)
            )
            fossil = language.evolve(lang.changes_between(0, mid), formed)
            self.assertEqual(fossil, lang.word(r, mid))

    def test_words_from_the_history_are_dated_and_sourced(self):
        history = small_history()
        lore = build(history)
        dictionary = lore["languages"][0]["dictionary"]
        self.assertEqual(dictionary["raid"]["since"], 20)
        self.assertEqual(dictionary["raid"]["event"], "event:e1")
        self.assertIn(dictionary["raid"]["origin"], ("coined", "borrowed"))
        origins = [entry["origin"] for entry in dictionary.values()]
        self.assertLessEqual(set(origins), {"native", "replaced", "coined", "borrowed"})
        # About 2% of words replaced a century leaves most of 15 centuries' words native.
        self.assertGreater(origins.count("native"), len(origins) // 2)

    def test_quality_rewards_distinct_words(self):
        lang = language.Language(3, "a", 0)
        words = {m: lang.word(m, 0) for m in language.MEANINGS}
        good = language.quality(words, lang.sounds)
        bad = language.quality(dict.fromkeys(words, ("t", "a", "t", "a")), lang.sounds)
        self.assertGreater(good["score"], 0.6)
        self.assertLess(bad["score"], 0.3)
        self.assertEqual(bad["distinct"], 0.0)


def small_layers():
    """Land for small_history: grassland with a lake, a river and a hill 1 km high near the
    first hearths, and the sea far to the south."""
    shape = (100, 100)
    y, x = np.mgrid[0:100, 0:100]
    elevation = (100 + 1000 * np.exp(-((y - 10) ** 2 + (x - 10) ** 2) / 20.0)).astype("float32")
    ocean = y >= 90
    lake = np.full(shape, -1, dtype="int32")
    lake[5:7, 5:7] = 0
    flow = np.zeros(shape, dtype="int32")
    flow[0:40, 20] = 200
    biome = np.ones(shape, dtype="uint8")
    biome[ocean | (lake >= 0)] = 255
    return {
        "elevation_m": elevation,
        "ocean": ocean,
        "lake_id": lake,
        "contributing_km2": flow,
        "temperature_c": np.full(shape, 10.0),
        "moisture_ratio": np.full(shape, 1.0),
        "biome_id": biome,
    }


def saved_with_layers(history, folder):
    folder = Path(folder)
    np.savez(folder / "layers.npz", **small_layers())
    path = folder / document.FILE
    document.save(path, document.regional_lore(history, HEADER, folder / "layers.npz"))
    return path


class MythTests(unittest.TestCase):
    def test_every_people_holds_myths_anchored_in_its_land(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved_with_layers(history, folder))
            self.assertEqual(lore.problems, [])
            self.assertEqual(check_lore(history, lore), [])
        self.assertEqual(len(lore.myths), 2 * len(history["peoples"]))
        creation = lore.myths["k0:creation"]
        self.assertGreaterEqual(sum(e["anchor"] is not None for e in creation["episodes"]), 3)
        self.assertTrue(all(e["status"] == "belief" for e in creation["episodes"]))
        holy = [n for n in lore.data["entities"] if n["module"] == "myth"]
        self.assertTrue(holy and all(lore.vocabulary["entities"][n["kind"]]["holy"] for n in holy))

    def test_a_daughter_inherits_cognate_gods_and_tells_its_flight(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved_with_layers(history, folder))
        daughter, parent = lore.myths["k2:origin"], lore.myths["k0:origin"]
        self.assertEqual((daughter["parent"], daughter["born"]), ("myth:k0:origin", 20))
        flight = next(e for e in daughter["episodes"] if e["motif"] == "flight")
        self.assertEqual(flight["values"], {"fled_from": "place:3", "year": 20})
        self.assertIn("add_flight", [c["change"] for c in daughter["changes"]])
        self.assertNotIn("sign", [e["motif"] for e in daughter["episodes"]])
        self.assertIn("sign", [e["motif"] for e in parent["episodes"]])
        slots = {s["id"]: s for s in lore.data["slots"]}
        for d in lore.myths["k2:creation"]["deities"]:
            slot = slots[lore.get(d["figure"])["name"].removeprefix("slot:")]
            cognate = slots[slot["roles"]["cognate_of"].removeprefix("slot:")]
            self.assertEqual(slot["values"]["formed_sounds"], cognate["values"]["formed_sounds"])

    def test_a_founding_myth_reads_only_year_0(self):
        history = small_history()
        cut = copy.deepcopy(history)
        cut["events"] = [e for e in cut["events"] if e["year"] <= 0]
        cut["snapshots"] = [s for s in cut["snapshots"] if s["year"] <= 0]
        cut["peoples"] = [p for p in cut["peoples"] if p.get("year", 0) <= 0]
        full = myth.Myths(history, small_layers()).all()
        alone = myth.Myths(cut, small_layers()).all()
        self.assertEqual(full[:2], alone)

    def test_the_checker_judges_myth_claims_and_anchors(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved_with_layers(history, folder))
            claims = [c for c in lore.data["claims"] if c["predicate"] in myth_predicates()]
            self.assertTrue(claims)
            for claim in claims:
                original = claim["status"]
                claim["status"] = "false" if original != "false" else "true"
                failures = check_lore(history, lore)
                self.assertTrue(any(f.startswith(claim["id"] + " ") for f in failures), claim)
                claim["status"] = original
            episode = next(e for e in lore.myths["k0:creation"]["episodes"] if e["anchor"])
            episode["anchor"]["x"] += 30
            self.assertTrue(any("does not hold" in f for f in check_lore(history, lore)))

    def test_a_daughter_remembers_a_beginning_its_refuge_cannot_support(self):
        history = small_history()
        myths = myth.Myths(history, small_layers())
        parent = copy.deepcopy(myths.of(0))
        parent["creation"][0] |= {"motif": "baked_by_sun", "anchor": None}
        myths.homes[2]["facts"] = dict(myths.homes[2]["facts"], dry=False)
        daughter = myths.inherit(2, parent)
        beginning = daughter["creation"][0]
        self.assertEqual(beginning["motif"], "baked_by_sun")
        self.assertEqual(
            beginning["anchor"],
            {"feature": "hearth", "cell": myths.cell(parent["hearth"]), "homeland": 0},
        )
        self.assertIn("remember", [c["change"] for c in daughter["changes"]])
        # A granddaughter keeps the memory of the same homeland, with no new change.
        again = myths.inherit(2, daughter | {"people": 2})
        self.assertEqual(again["creation"][0]["anchor"], beginning["anchor"])

    def test_the_checker_wants_a_remembered_homeland_to_be_an_ancestors(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved_with_layers(history, folder))
            episode = next(e for e in lore.myths["k0:creation"]["episodes"] if e["anchor"])
            episode["anchor"]["homeland"] = "people:1"
            failures = check_lore(history, lore)
        self.assertTrue(any("remembers no ancestor's homeland" in f for f in failures))

    def test_rare_motifs_are_drawn_evenly_with_a_small_weight(self):
        self.assertTrue(all(0 < w < 1 for w in myth.RARE.values()))
        no_sea = dict.fromkeys(myth.FACTS, True) | {"sea": False}
        self.assertFalse(myth.eligible("over_the_sea", no_sea))
        names = ["always_was", "parted_parents"]
        draws = [myth.pick_evenly(myth.seeded(1, "test", i), names) for i in range(3000)]
        self.assertAlmostEqual(draws.count("always_was") / len(draws), 1 / 3, delta=0.03)

    def test_a_duty_lapses_only_by_the_peoples_own_record(self):
        class Record:
            width = 100
            sites = {1: {"cell": 101}, 2: {"cell": 110}, 3: {"cell": 9000}, 9: {"cell": 9900}}

            def __init__(self, rows):
                self.rows = rows

            def people(self, place, year):
                r = self.rows[place].get(year)
                return None if r is None else r["who"]

        def row(households=10, abandoned=False, polity=None, who=0):
            return {"households": households, "abandoned": abandoned, "polity": polity, "who": who}

        def lapse(rows, duty):
            return myth.duty_lapsed(Record(rows), 0, 1, 0, duty, 30, None)

        hearth = {0: row(polity=1), 10: row(20, polity=1), 20: row(30, polity=1)}
        self.assertIsNone(lapse({1: hearth}, "keep_hearth"))
        self.assertIsNone(lapse({1: hearth}, "take_no_lord"))
        dwindled = hearth | {20: row(9, polity=1)}
        self.assertEqual(lapse({1: dwindled}, "keep_hearth"), "dwindled")
        village = {0: row(polity=3), 10: row(abandoned=True, polity=3)}
        self.assertEqual(lapse({1: hearth, 3: village}, "keep_hearth"), "place_abandoned")
        # A place of another people emptying is not this people's lapse.
        theirs = {y: r | {"who": 1} for y, r in village.items()}
        self.assertIsNone(lapse({1: hearth, 3: theirs}, "keep_hearth"))
        ruled = {0: row(polity=9), 10: row(polity=9)}
        foreign = {0: row(polity=9, who=1), 10: row(polity=9, who=1)}
        self.assertEqual(lapse({1: hearth, 3: ruled, 9: foreign}, "take_no_lord"), "place_ruled")
        self.assertEqual(lapse({1: hearth, 2: ruled, 9: foreign}, "take_no_lord"), "homeland_ruled")
        # Ruled from one of the people's own capitals is no lord.
        own = {y: r | {"who": 0} for y, r in foreign.items()}
        self.assertIsNone(lapse({1: hearth, 3: ruled, 9: own}, "take_no_lord"))

    def test_blame_is_told_only_where_the_duty_lapsed(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved_with_layers(history, folder))
            blamed = [c for c in lore.data["claims"] if c["predicate"] == "punished_for"]
        self.assertTrue(all(c["status"] == "unsupported" for c in blamed))

    def test_without_layers_there_are_no_myths(self):
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(small_history(), folder))
        self.assertEqual(lore.myths, {})


def traded_history():
    """The small history with goods carried between the mother place and two daughters, and a
    market at a daughter in year 10."""
    history = small_history()
    last = history["snapshots"][-1]
    last["routes"] = [
        {"id": "0-1", "from": 0, "to": 1, "food": 1.0, "ore": 0.0, "fuel": 0.0, "metal": 0.0},
        {"id": "0-2", "from": 2, "to": 0, "food": 0.5, "ore": 0.0, "fuel": 0.0, "metal": 0.0},
        {"id": "0-50", "from": 0, "to": 50, "food": 0.0, "ore": 0.0, "fuel": 0.0, "metal": 0.0},
    ]
    history["events"].append(
        {"id": "e4", "year": 10, "site": 1, "type": "market_opened", "details": {}}
    )
    return history


class CommonTests(unittest.TestCase):
    def test_all_authored_famine_epithets_pass_the_common_name_filter(self):
        bad = offensive.default()
        for name in [*FEATURE_NAMES, *GENERIC_NAMES]:
            for ordinal in ["", *ORDINALS]:
                with self.subTest(name=name, ordinal=ordinal):
                    self.assertIsNone(bad.match(name.replace("the ", f"the {ordinal} ", 1) + " of"))

    def test_short_entries_match_whole_words_and_long_ones_inside_words(self):
        bad = offensive.Filter({"xx": ["Ab", "zort", "Fëlk", "two words", "日本"]})
        self.assertEqual((bad.used, bad.skipped), ({"xx": 3}, {"xx": 2}))
        self.assertEqual(bad.match("Ab"), "ab")
        self.assertIsNone(bad.match("Abbor"))
        self.assertEqual(bad.match("Grand-Ab"), "ab")
        self.assertEqual(bad.match("Kazortan"), "zort")
        self.assertEqual(bad.match("Felkmoor"), "felk")
        self.assertEqual(bad.match("Greenab", parts=["green", "ab"]), "ab")
        allowed = offensive.Filter({"xx": ["zort"]}, allow=["kazortan"])
        self.assertIsNone(allowed.match("Kazortan"))
        self.assertEqual(allowed.match("Zortel"), "zort")

    def test_a_flagged_name_is_redrawn_the_same_way_every_time(self):
        def draw(bad):
            drawer = names.Names(World(small_history()), bad=bad)
            value = drawer.draw(
                0,
                lambda lang, rng, long: names.place_name(lang, rng, 0, (["town"], []), long),
                "slot:p9:name",
                0,
                (4, 11),
            )[0]
            return value, drawer.rejected

        first, none = draw(offensive.Filter({}))
        again, rejected = draw(offensive.Filter({"xx": [first]}))
        self.assertEqual(none, {})
        self.assertNotEqual(again, first)
        self.assertEqual(rejected, {"slot:p9:name": 1})
        self.assertEqual(draw(offensive.Filter({"xx": [first]}))[0], again)

    def test_common_grows_from_the_largest_trade_network(self):
        net = common.network(World(traded_history()))
        self.assertEqual((net["places"], net["source"], net["since"]), ([0, 1, 2], 0, 10))
        self.assertIsNone(common.network(World(small_history()))["source"])

    def test_every_name_has_a_common_form_and_the_checker_reads_it_again(self):
        history = traded_history()
        with tempfile.TemporaryDirectory() as folder:
            path = saved(history, folder)
            lore = LoreFile(path)
            self.assertEqual(check_lore(history, lore), [])
            self.assertEqual(lore.data["common"]["based_on"], "people:0")
            commons = [s for s in lore.data["slots"] if s["kind"] == "common_name"]
            places = [s for s in lore.data["slots"] if s["kind"] == "place_name"]
            self.assertEqual(len([c for c in commons if c["id"].startswith("p")]), len(places))
            for c in commons:
                if c["values"]["how"] == "kept":
                    self.assertIsNone(c["value"])
                    self.assertEqual(lore.text(f"slot:{c['id']}"), lore.text(c["roles"]["of"]))
            kept = next(c for c in commons if c["values"]["how"] == "kept")
            # A Common name made from a native one is rendered from it, so renaming the native
            # name renames it too.
            lore.records[kept["roles"]["of"]]["value"] = "Elsewhere"
            self.assertEqual(lore.text(f"slot:{kept['id']}"), "Elsewhere")
            kept["values"]["pattern"] = "Nowhere"
            self.assertTrue(any("not the native one" in f for f in check_lore(history, lore)))

    def test_a_calque_is_made_only_of_a_transparent_name(self):
        lang = language.Tongues(World(small_history())).of(0)
        form = lang.join([lang.word("green"), lang.word("hill")])
        value = lang.sounds.spell(form)
        self.assertTrue(common.transparent(lang, "place_name", value, ["green", "hill"]))
        self.assertFalse(common.transparent(lang, "place_name", value + "a", ["green", "hill"]))
        self.assertFalse(common.transparent(lang, "place_name", value, ["green", None]))
        self.assertEqual(common.place_order(["hill", "green"]), ["green", "hill"])
        self.assertEqual(common.compound(["green", "hill"]), "Greenhill")
        self.assertEqual(
            common.house_words(["wolf", "grey", "plural"]),
            ("the Grey Wolves", ["grey", "wolf", "plural"]),
        )
        self.assertEqual(common.deity_epithet(["father", "sky"])[0], "the Sky Father")
        self.assertEqual(common.literal("{of} Hill"), "     Hill")
        self.assertEqual(
            common.fallback_qualifiers(["old", "north", "iron", "green"], ["market"], ["iron"]),
            ["old", "market", "north", "green"],
        )
        slots = {
            "slot:p1:name": {"kind": "place_name", "value": "Tzom"},
            "slot:p1:common": {
                "kind": "common_name",
                "of": "slot:p1:name",
                "value": None,
                "pattern": "{of} Hill",
            },
            "slot:s1:name": {
                "kind": "famine_name",
                "place": 1,
                "value": None,
                "epithet": "the Long Dry",
                "pattern": "{epithet} of {place}",
            },
            "slot:s1:common": {
                "kind": "common_name",
                "of": "slot:s1:name",
                "place": 1,
                "value": None,
                "pattern": "the Long Dry of {place}",
            },
        }
        self.assertEqual(common.render(slots, "slot:s1:name"), "the Long Dry of Tzom")
        self.assertEqual(common.render(slots, "slot:s1:common"), "the Long Dry of Tzom Hill")
        slots["slot:p1:name"]["value"] = "Kess"
        self.assertEqual(common.render(slots, "slot:s1:common"), "the Long Dry of Kess Hill")

    def test_the_checker_finds_a_planted_bad_word(self):
        history = small_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
            place = next(s for s in lore.data["slots"] if s["kind"] == "place_name")
            words = Path(folder) / "words"
            words.mkdir()
            (words / "xx").write_text(place["value"].lower(), encoding="utf-8")
            failures = check_bad_words(lore, words)
        self.assertTrue(any(place["id"] in f for f in failures))

    def test_the_reader_shows_common_first_and_native_on_request(self):
        history = traded_history()
        with tempfile.TemporaryDirectory() as folder:
            lore = LoreFile(saved(history, folder))
        for c in (s for s in lore.data["slots"] if s["kind"] == "common_name"):
            if c["id"].startswith("p") and c["values"]["how"] == "calque":
                pid = int(c["id"].split(":")[0][1:])
                native = lore.name(f"place:{pid}")
                self.assertEqual(lore.display(f"place:{pid}"), f"{c['value']} ({native})")
                lore.native_only = True
                self.assertEqual(lore.display(f"place:{pid}"), native)
                lore.native_only = False
        realm_less = lore.display("place:50")
        self.assertIn(lore.name("place:50"), realm_less)


def myth_predicates():
    return ("covenant_kept", "punished_for", "here_from_the_first")


if __name__ == "__main__":
    unittest.main()
