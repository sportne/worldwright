"""A filter for names that spell an offensive or vulgar word in a real language.

The words are LDNOOBW's lists (CC BY 4.0), kept unchanged in badwords/ with their license; see
badwords/NOTICE.md. Names are spelled in the letters a-z, so only entries that are those letters
once lowercased and stripped of accents are used. An entry of three letters or fewer matches
only a whole word; a longer one also matches inside a word. See docs/common-tongue.md.
"""

import hashlib
import re
import unicodedata
from pathlib import Path

SOURCE = "LDNOOBW"
COMMIT = "5faf2ba42d7b1c0977169ec3611df25a3c08eb13"
DIRECTORY = Path(__file__).with_name("badwords")
NOT_LISTS = {"LICENSE", "README.md", "USERS.md", "NOTICE.md"}
SHORT = 3  # entries this long or shorter match only whole words


def plain(text):
    """Lowercase letters with accents removed."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


class Filter:
    def __init__(self, entries, allow=(), version=None):
        """entries maps a language code to its listed words."""
        self.used, self.skipped = {}, {}
        self.short, self.long = set(), set()
        for language, words in sorted(entries.items()):
            used = 0
            for word in words:
                word = plain(word.strip())
                if not re.fullmatch("[a-z]+", word):
                    self.skipped[language] = self.skipped.get(language, 0) + bool(word)
                    continue
                used += 1
                (self.short if len(word) <= SHORT else self.long).add(word)
            self.used[language] = used
        self.lengths = sorted({len(w) for w in self.long})
        self.allow = {plain(w) for w in allow}
        self.version = version

    @classmethod
    def load(cls, directory=DIRECTORY, allow=()):
        files = sorted(p for p in directory.iterdir() if p.is_file() and p.name not in NOT_LISTS)
        digest = hashlib.sha256()
        entries = {}
        for path in files:
            # Lines, not bytes, so a checkout's line endings do not change the digest.
            lines = path.read_bytes().decode("utf-8").splitlines()
            digest.update(path.name.encode() + b"\0" + "\n".join(lines).encode("utf-8"))
            entries[path.name] = lines
        version = {"source": SOURCE, "commit": COMMIT, "sha256": digest.hexdigest()}
        return cls(entries, allow, version)

    def match(self, text, parts=()):
        """The first listed word text spells, or None. text is split into words at spaces and
        hyphens; parts are further whole words to test, such as a compound's parts."""
        words = [w for w in re.split(r"[\s\-]+", plain(text)) if w]
        for word in [*words, *(plain(p) for p in parts)]:
            if word in self.allow:
                continue
            if word in self.short or word in self.long:
                return word
        for word in words:
            if word in self.allow:
                continue
            for n in self.lengths:
                for i in range(len(word) - n + 1):
                    if word[i : i + n] in self.long:
                        return word[i : i + n]
        return None

    def flags(self, *texts):
        return any(t is not None and self.match(t) is not None for t in texts)

    def record(self):
        """The filter as the lore file records it, without the words."""
        return dict(self.version or {}) | {
            "used": dict(sorted(self.used.items())),
            "unusable": dict(sorted((k, v) for k, v in self.skipped.items() if v)),
            "short_whole_word_only": SHORT,
        }


_LOADED = None


def default():
    """The repository's filter, loaded once."""
    global _LOADED
    if _LOADED is None:
        _LOADED = Filter.load()
    return _LOADED
