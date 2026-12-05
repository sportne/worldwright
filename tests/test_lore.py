import ast
import copy
import tempfile
import unittest
from pathlib import Path

from check_lore import check_lore

from worldwright.lore import document, reader
from worldwright.lore.modules import build
from worldwright.lore.reader import LoreFile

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
        self.assertEqual(check_lore(history, lore), ([], []))
        refuge = lore.places[4]["lore"]
        self.assertIn("refugee_community", refuge["identities"])
        unprovoked = next(c for c in lore.data["claims"] if c["predicate"] == "raid_unprovoked")
        self.assertEqual((unprovoked["speaker"], unprovoked["status"]), ("place:4", "true"))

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
            failures, _ = check_lore(history, lore)
            self.assertTrue(any(f.startswith(claim["id"] + " ") for f in failures), claim)
            claim["status"] = original

    def test_the_writer_refuses_fields_the_vocabulary_does_not_declare(self):
        history = small_history()
        built = build(copy.deepcopy(history))
        built["situations"][0]["mood"] = "grim"
        with self.assertRaisesRegex(ValueError, "undeclared key mood"):
            document.document(history, HEADER, built)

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
        self.assertLessEqual(modules, {"argparse", "collections", "gzip", "json", "pathlib"})


if __name__ == "__main__":
    unittest.main()
