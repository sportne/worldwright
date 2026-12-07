"""The First Hearth, an authored telling of two myths from seed 41.

The authored English passages are the source for both editions.
"""

from .language import Tongues
from .prose import ProseTranslator
from .sift import World

PASSAGES = {
    "lake": (
        "When {water} called the first {people} out of the lake, they came ashore shivering. "
        "The children needed a fire. Everywhere their parents tried to build one, water seeped "
        "up around their feet. A girl searching for dry wood saw a bird land on a flat rock "
        "with a twig in its beak."
    ),
    "bird": (
        "The bird dropped the twig. The girl picked it up. Its underside was dry. "
        "She called her father over, and together they gathered enough wood to light a fire "
        "on the rock. That was how the bird showed the {people} where to build their first hearth."
    ),
    "bread": (
        "{earth} gave the people seed. By harvest time they had grain to grind, and the girl "
        "baked a little loaf in the ashes of that same fire. She had made it for her brother. "
        "As she brushed off the ash, a man held out his hand."
    ),
    "lord": (
        "“Give me the first loaf from every baking,” he said. “I'll guard the fire through the "
        "winter. You can sleep, and I'll decide who has a share.” Some were ready to agree. "
        "They knew what it cost to sit up all night feeding a fire. But the girl broke the loaf "
        "in two. She gave half to her brother and held the other half out to the man. "
        "“You can eat with us,” she said. “My brother can get his share from me.”"
    ),
    "covenant": (
        "That night her father tended the fire. The next night another family did it. "
        "At the hearth the {people} promised {sky} that they would take no lord. "
        "{sky} promised them something in return. As long as they kept that oath, "
        "the great sickness would pass their hearth by."
    ),
    "answer": (
        "Years later, when the girl was an old woman, she told a child about that first winter. "
        "“I know how it ends,” the child said. “The man who guarded the fire became your lord.” "
        "The old woman took a loaf out of the ashes and gave the child the first piece. "
        "“We did not take a lord.”"
    ),
}


def first_hearth_source(lore):
    """Bind this one trial to its recorded tradition, including its covenant and sign."""
    if lore is None or lore.world["seed"] != 41:
        return None
    creation = lore.myths.get("k0:creation")
    origin = lore.myths.get("k0:origin")
    if not creation or not origin or any(m["told"] != "living" for m in (creation, origin)):
        return None
    episodes = {e["motif"]: e for m in (creation, origin) for e in m["episodes"]}
    required = {
        "footprint_lake",
        "river_path",
        "risen_from_water",
        "sign",
        "gift_of_grain",
        "covenant",
    }
    if not required <= episodes.keys():
        return None
    water = episodes["risen_from_water"]["deity"]
    if (
        episodes["footprint_lake"]["deity"] != water
        or episodes["river_path"]["deity"] != water
        or episodes["sign"]["values"].get("animal") != "bird"
        or episodes["covenant"]["values"] != {"promise": "no_sickness", "duty": "take_no_lord"}
    ):
        return None
    roles = {
        "water": water,
        "earth": episodes["gift_of_grain"]["deity"],
        "sky": episodes["covenant"]["deity"],
    }
    roles["people"] = origin["people"]
    names = {role: lore.name(ref) for role, ref in roles.items()}
    _, people = lore.parse(origin["people"])
    return {
        "id": "book.first_hearth",
        "language": people,
        "names": tuple(names.values()),
        "people": lore.name(origin["people"]),
        "place": lore.name(origin["hearth"]),
        "year": lore.settings["told_in"],
        "sources": ["myth:" + m["id"] for m in (creation, origin)],
        "title": "The First Hearth",
        "passages": {key: pattern.format(**names) for key, pattern in PASSAGES.items()},
    }


def first_hearth(history, lore):
    book = first_hearth_source(lore)
    if book is None:
        return None
    language = Tongues(World(history)).of(book["language"])
    translator = ProseTranslator(language, book["year"], book["names"])
    result = {
        **book,
        "titles": {"english": book["title"]},
        "passages": [{"id": key, "english": text} for key, text in book["passages"].items()],
    }
    try:
        title = translator.render(book["title"], title=True)
        native = [translator.render(p["english"]) for p in result["passages"]]
    except ValueError as exc:
        result["translation_issue"] = str(exc)
    else:
        result["titles"]["fezoun"] = title
        for passage, text in zip(result["passages"], native, strict=True):
            passage["fezoun"] = text
    return result
