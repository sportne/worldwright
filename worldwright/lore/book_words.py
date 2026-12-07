"""Inventory target-language vocabulary required by a region's English books."""

import argparse
import gzip
import json
import re
from itertools import groupby
from operator import itemgetter
from pathlib import Path

from .first_hearth import first_hearth_source
from .language import Tongues
from .prose import PROSE_BOUNDARIES, ProseTranslator, english_vocabulary
from .reader import LoreFile
from .sift import World


class VocabularyReader(ProseTranslator):
    """Observe the words actually selected by the same grammar used for reading."""

    def word(self, meaning):
        self.required.add(meaning)
        return super().word(meaning)

    def scan(self, books):
        entries, proper, issues, unknown, source_words = {}, {}, [], {}, {}
        english = set().union(*english_vocabulary().values())
        for book in books:
            self.bind_names(book["names"])
            sections = [(False, k, v) for k, v in book["passages"].items()]
            if book.get("title"):
                sections.insert(0, (True, "title", book["title"]))
            for title, key, text in sections:
                for span in PROSE_BOUNDARIES.split(text)[::2]:
                    if not span.strip(" ,\r\n\t"):
                        continue
                    self.required = set()
                    try:
                        normalized = self.normalize(span.strip())
                        for token in re.findall(r"@\d+|[^\W\d]+", normalized):
                            if token.startswith("@"):
                                name = self.names[int(token[1:])]
                                proper.setdefault(name, set()).add(book["id"])
                            elif token != "s":
                                source_words.setdefault(token, set()).add(book["id"])
                                if token not in english:
                                    unknown.setdefault(token, set()).add(book["id"])
                        tree = self.parse(span.strip(), title)
                    except ValueError as exc:
                        issues.append({"book": book["id"], "passage": key, "error": str(exc)})
                        continue
                    self.units(tree)
                    for meaning in self.required:
                        entries.setdefault(meaning, set()).add(book["id"])
        words = {}
        for meaning, sources in sorted(entries.items()):
            form = self.lang.word(meaning, self.year)
            status = "saved"
            if form is None:
                form = self.extra.get(meaning)
                status = "literary" if form else "missing"
            words[meaning] = {
                "status": status,
                "form": self.lang.sounds.spell(form).lower() if form else None,
                "books": sorted(sources),
            }
        return {
            "books": sorted(b["id"] for b in books),
            "words": words,
            "english_forms": {k: sorted(v) for k, v in sorted(source_words.items())},
            "names": {k: sorted(v) for k, v in sorted(proper.items())},
            "unrecognized_english": {k: sorted(v) for k, v in sorted(unknown.items())},
            "unparsed": issues,
        }


def inventory(books, tongues):
    key = itemgetter("language", "year")
    reports = []
    for (people, year), group in groupby(sorted(books, key=key), key):
        works = sorted(group, key=itemgetter("id"))
        reader = VocabularyReader(tongues.of(people), year)
        reports.append({"people": people, "year": year, **reader.scan(works)})
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region", type=Path)
    parser.add_argument(
        "--add",
        nargs=3,
        metavar=("PEOPLE", "YEAR", "FILE"),
        action="append",
        default=[],
        help="include a UTF-8 English manuscript for this people and year",
    )
    parser.add_argument(
        "--name", action="append", default=[], help="proper name in added manuscripts"
    )
    parser.add_argument("--output", type=Path, help="write UTF-8 JSON here instead of stdout")
    args = parser.parse_args()
    try:
        with gzip.open(args.region / "history.json.gz", "rt", encoding="utf-8") as f:
            world = World(json.load(f))
        lore = LoreFile(args.region) if (args.region / "lore.json.gz").is_file() else None
        book = first_hearth_source(lore)
        books = [book] if book else []
        for people, year, path in args.add:
            people, year = int(people), int(year)
            if (
                not 0 <= people < len(world.peoples)
                or not world.peoples[people].get("year", 0) <= year <= world.years[-1]
            ):
                parser.error(f"invalid people/year for this region: {people}/{year}")
            source = Path(path)
            names = set(args.name)
            if lore:
                names.update(lore.native_names())
            books.append(
                {
                    "id": str(source),
                    "language": people,
                    "year": year,
                    "names": names,
                    "passages": {"body": source.read_text(encoding="utf-8-sig")},
                }
            )
        data = {"seed": world.seed, "languages": inventory(books, Tongues(world))}
        report = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.write_text(report, encoding="utf-8")
        else:
            print(report, end="")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
