# Common tongue rendered as English · design notes

The creator decided that the shared tongue of a world is rendered as English, following the convention by which Tolkien wrote the Common Speech, Westron, as English. This note turns that decision into a proposal for review. Nothing here is implemented, and nothing below is a requirement until the creator answers the [questions](#questions-for-the-creator).

## What is here today

- Library 3's provider tongues-v2 gives each people a generated naming language ([languages](languages.md)). Every place, people, figure, house, realm and deity has a name slot in `lore.json.gz` whose value is in its people's tongue. Most slots record what each word means (`meaning`, such as `["green", "hill"]`, or `null` for a root with none), and place and house names also record the form they took when formed and the years they aged through.
- The meaning keys are already English words, and `worldwright/lore/translate.py` reads simple English into any generated language.
- Some names are already English. Ruler epithets (*the Conqueror*, *the Long*) and famine epithets (*the Long Dry of Kessavor*) come from authored English lists, joined to native names. Common already exists in the lore without a name or a rule.
- A generated name sometimes spells an English word by chance, such as the sky god Rain on seed 9022 (design 52). Under the Common convention that is natural, and the creator does not count it as a defect.
- Rivers, lakes and peaks have ids in the saved files but no names. Library 5 holy places are not named yet.

## Prior work

The Dwarf Fortress wiki refused every fetch in this review (HTTP 429), so its row rests on search excerpts of its [name](https://dwarffortresswiki.org/index.php/DF2014:Name) and [XML dump](https://dwarffortresswiki.org/index.php/XML_dump) pages and on the word-symbol source that [languages](languages.md) already cites. It is secondary until those pages are read.

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Dwarf Fortress names ([name](https://dwarffortresswiki.org/index.php/DF2014:Name), [XML dump](https://dwarffortresswiki.org/index.php/XML_dump), [word symbols](https://dwarffortresswiki.org/index.php/Language_words.txt)); secondary | Every name is built from words of a race's language, and each word has an English gloss, so the game can show a native form beside an English translation, as in *Ustuthostust, "The Fortress of Gems"*. The legends export keeps the translated world and region names as a separate field (`altname`). By the wiki excerpt, a creature's first name is never translated, unlike all other names. | Keep the native and English forms of one name side by side, built from the same meanings. Leave personal names untranslated. | DF translates every meaningful name word for word, which gives its English forms a uniform, ornate register. Whether calquing only the transparent names reads better is the question here. |
| Tolkien's pseudotranslation ([overview](https://en.wikipedia.org/wiki/Pseudotranslation_in_The_Lord_of_the_Rings); Appendix F, "On Translation") | Tolkien "equated" Westron with English and translated its names: *Rivendell* for the Westron *Karningul*, itself a translation of Elvish *Imladris*. Westron names were "as a rule translations of older names". Elvish names stay as they are, and the tongue of Rohan, kin to Westron, is rendered in Old English. Left untranslated, a familiar name and a foreign one would look "equally remote" to a modern reader. | The principle: a name that is transparent to its speakers should be transparent to the reader, and an old or foreign name should stay opaque. Kinship between tongues can be shown by register. | Whether Worldwright's record of when a name stopped being transparent reproduces that contrast. |
| Tolkien's guide for translators ([overview](https://en.wikipedia.org/wiki/Translating_The_Lord_of_the_Rings)); read only in summary | Tolkien asked translators to render the English-rendered Common names into the target language by their meaning, and to leave the rest. | Store a Common name as meaning keys plus its English rendering, so a consumer can re-render Common in another language. | None for now. |
| Calques ([overview](https://en.wikipedia.org/wiki/Calque)) | A borrowing that translates a name part by part: *Black Forest* from *Schwarzwald*. Opaque names are borrowed as they sound: *London*, *Thames*. | The two forms a Common name takes: calqued or kept. | None for now. |
| Here Dragons Abound, naming of places ([part 1](https://heredragonsabound.blogspot.com/2018/06/the-naming-of-places-part-1.html), [part 6](https://heredragonsabound.blogspot.com/2018/07/the-naming-of-places-part-6-bay-watch.html)) | Separates descriptive names (*the Lost Coast*) from proper names with no meaning. Uses O'Leary's invented languages for proper names, for consistency, and adds a generic English word (*Point*, *Bay*) so a reader knows what kind of feature a name labels. | Descriptive English for features that have no name, and an English generic beside a native name. | Whether English generics beside native names read well in Worldwright's reader. |
| "Vaguely English settlement name generator" ([post](https://gmreflections.substack.com/p/vaguely-english-settlement-name-generator), 2025; no license stated, ideas only) | Two tables of English and northern English elements joined into one word, *Stone* + *Dale* → *Stonedale*, with a short glossary of element meanings (*dale*, valley; *tarn*, mountain lake). Suggests wearing names down (*Stondle*). | Closed compounds for settlement names, and a small set of English synonyms per meaning. | Its elements are chosen at random. Here every element must be true of the place. |
| Terasology NameGenerator ([repo](https://github.com/Terasology/NameGenerator), Apache 2.0) | Markov names with English prefixes such as *Market*, *Old* and *Nether* (*Nether Kirchen*, *Green Hophall*) at a set rate. | Precedent for an English qualifier beside a generated name. | None for now. |
| Azgaar's Fantasy Map Generator ([repo](https://github.com/Azgaar/Fantasy-Map-Generator), MIT; [third-party notes](https://deepwiki.com/Azgaar/Fantasy-Map-Generator/3.1-names-and-language-generation)) | Each culture names its towns from a Markov chain over a base of real names. One name per thing; no translation layer. | A contrast: a single name per culture loses the layering this proposal wants. | None for now. |
| Key to English Place-Names ([KEPN](https://kepn.nottingham.ac.uk/about), University of Nottingham) | Each English place-name has a meaning, its elements and each element's language. | A reference for real English elements and what they mean, when choosing synonyms. No data copied. | None for now. |
| GeoNames ([site](https://www.geonames.org/), CC BY 4.0 per the site) | An open gazetteer of real places with populations. | A check for Common names that clash with real places, run at trial time and kept out of the repository. | The size threshold at which a clash matters. |

## What Common is

**Proposed:** Common is the trade speech of the world's largest trade network in the year the lore is told. It grew from the tongue of the people that holds most of that network's households, and Worldwright renders it as English.

- **From the history.** The saved history records which routes were used each decade, each place's people and households, markets opened and cities that emerged. The network is the largest connected set of places joined by used routes in the last census, by households. Common's source is the people holding the most households in it. Its year is the first `market_opened` or `city_emerged` event of that people within the network, else year 0. All of it is read from the saved history, offline, like every other lore record. No outcome changes.
- **What it means in the world.** Common's words are its source people's words in the year the lore is told. Its sounds are real and the translator can write them. English is only how they are shown. Places on the network speak Common beside their own tongue, and places off it do not.
- **The fallback.** A world whose largest network falls under 10% of living households, or has no network at all, has no in-world Common. It keeps Common only as a convention of the telling: English forms with no speakers. The record says which.
- **Independent of consumers.** Common is a fact of the world, like a river's course. A renderer may show the English forms or not. A consumer such as Wayscribe decides which names a traveller has heard. Player knowledge plays no part.

Two alternatives were considered. Common as a founding people's tongue that spread by founding the most places is simpler but ignores trade, which is what a lingua franca is for. Common as a convention of the telling only is simplest of all and needs no history, but gives no answer to who says a name in Common. The trial reports which people each of the three rules would choose (readout 6), since they may differ only rarely.

## Which names take a Common form

Examples are illustrative; only *Rain* is from a generated world.

| Named thing | Common form | Example |
| --- | --- | --- |
| Place | A calque if the name is still transparent in the told year, else the native name kept | *Greenhill* for a native *green hill*; *Tzomtzaim* kept |
| House | A calque if transparent, else kept | *the Grey Wolves* |
| Realm | The polity's kind and its capital's Common name | *the Kingdom of Greenhill* |
| Deity | The native name kept, with a Common epithet: its year-0 meaning in English | *Rain, the Sky Father*, if Rain's year-0 meaning was *sky father* |
| Ruler, famine | Epithets are already Common. The joined native place name takes its Common form | *Tzomrun the Conqueror*; *the Long Dry of Greenhill* |
| People | The people's own name kept | *the Firzuhu* |
| Figure | The personal name kept, as Dwarf Fortress keeps first names | *Zeirauth*, though it means wolf-heart |
| River, lake, peak | Deferred to place-lore: a descriptive English name, since these have no native name yet | *the Salt River*, *Black Lake* |

### How a Common name is built

1. **Transparent or opaque.** A name is transparent in the told year if its holder still speaks the tongue it was formed in (it has not changed hands, been abandoned or become a fossil) and each meaningful part is still that tongue's current word for its meaning, worn by the same sound changes. A replaced word, a compound shortened to its first syllable, or a root with no meaning makes it opaque. This is Tolkien's contrast, read from the record the names already keep: young names are transparent, old and foreign ones are not.
2. **Calque.** A transparent name whose every part has a meaning is translated, part by part, into English words in English order, modifier first, whatever the native compound order. Settlement and house names are closed compounds (*Greenhill*, *Oldwell*). Feature names, later, are open (*Black Lake*).
3. **Kept.** An opaque name, or one with a meaningless root, is kept as the native spelling. This is how English keeps *London*. Partial calques, such as a kept root with an English head (*Tzom Hill*), are not in the first increment. The trial counts how many names would take one.
4. **English words.** Each meaning key has one to three English words of the same meaning, authored in a small table and reviewed by the creator: *hill* or *down*, *wood* or *holt*, *town* or *stead*. A seeded draw picks one per name, on keys no existing draw uses. Plain modern words are proposed. Archaic elements such as *-ton*, *-wick* or *-by* could later mark fossil names or kin tongues, as Tolkien used Old English for Rohan.
5. **Unique.** Two places on one world may not share a Common name. A second *Greenhill* first tries the other English words for its meanings, then a qualifier true of the place (*North Greenhill*), and is otherwise kept native. Fallbacks are counted.
6. **Descriptive compounds** built from geography and history, such as *Saltmarsh* or *Stonebridge*, are reserved for things with no native name: rivers, lakes, peaks and holy places, with the place-lore work. They read the same facts that `names.place_facts` reads, so a name is never false of its feature.

### In the lore file and the reader

- **A `common` section** records the convention: `based_on` (a people, or null for the telling only), `since`, the network's places, the provider (`common-en-v1`) and the English word table's version.
- **A new slot kind `common_name`** for each named thing: `slot:p12:common` beside `slot:p12:name`. Roles: `of`, the native name slot. Values: `value` (the English string), `how` (`calque`, `kept`, `epithet` or `kind`), `words` (the meaning keys in English order), and `fallback` if uniqueness forced one. Storing meaning keys lets a consumer re-render Common in another language, as Tolkien's translators did.
- **Appended.** Common slots follow every slot libraries 4 and 5 write, so no existing record changes its id or bytes. Existing native values stay as they are: *the Long Dry of Kessavor* keeps its value, and its Common slot reads *the Long Dry of Greenhill*.
- **The reader** shows the Common form first and the native form after it when they differ, *Greenhill (Tzomtzaim)*, and the native form alone when it is kept. A flag shows native forms only. `reader.name(ref)` keeps its current meaning, and a new `reader.common(ref)` returns the Common form.

## Interactions

- **Translator.** Writing English "in Common" in-world means writing it in Common's source tongue, so `translate REGION common "text"` resolves to that people. When curated English names a place by its Common form, the translator writes it in the target people's own form: the native name for its own places, else the Common name's native original. A gloss can show Common names in place of native ones.
- **Truth.** A Common name is a slot, not a claim, so it changes no claim's status. A calque repeats a meaning the native name already validated. The validator re-derives the network, the source people and every Common form from the history and the native slots, and fails on any difference.
- **Speakers.** Claims refer to places by id and stay so. In rendering, a speaker names its own people's places in its own tongue. It names others' places in Common if its people is on the network, and otherwise by the holder's native name. A tool rendering a speaker's words can then show a refuge people that never traded saying *Tzomtzaim* where a market town says *Greenhill*.
- **Swapping.** Redrawing a native name re-derives its Common slot, as a redrawn deity name re-derives its cognates. Redrawing a Common slot's English words changes only that slot.
- **Determinism.** One new seeded stream, keyed `common`, for the choice among English words. Everything else is a rule over the saved history and native slots. Iteration is over sorted ids, so `PYTHONHASHSEED` cannot change bytes.

## Risks and how each is checked

| Risk | Check |
| --- | --- |
| Bland, repetitive English: 11 heads and 13 qualifiers give few combinations, and *Oldtown* could fill a map | The uniqueness rule, the synonym table, and readouts of fallbacks, the most frequent English words and the top ten Common names per world |
| Clashes with well-known real places or brands (*Newcastle*, *Redwood*, *Ironwood*) | At trial time, compare every Common name with GeoNames places of 100,000 people or more and a short authored list of brands. An exact match fails, and matches with smaller places are reported. Most English-looking names match some small real place, which the convention accepts, as with Tolkien's *Bywater*. The data stays outside the repository. |
| Native names that spell English words by chance (*Rain*) | Accepted by the creator. Reported with a dictionary check, so a reader can tell *Rain* the god from rain. Offensive English words would need a rejection list in the name draw, which would change existing names, so that is a separate change for approval. |
| Common hides the generated languages | The reader shows both forms, and opaque names stay native. The readout reports the calque share. |
| English register clashes with native forms in one line | The creator reads samples from each world. |
| The network rule picks a minor people, or swings between seeds | Readout of the network's share of living households and of the people each of the three candidate rules picks. |
| Lore bytes change | Expectation 1 below. |

## Trial, frozen with this proposal

Frozen before any Common name exists, and subject to the creator's answers. The coordinator assigns the design number when it runs. If approved, library 6 implements the first increment in `worldwright/lore/`: the `common` section and Common slots for places, houses, realms, deity epithets and famine values. Seeds 9022 (arid), 9001 (tropical) and 41 (cold), told in 1500 with supernatural none. The baseline is the lore library on main when the trial runs, regenerated and recorded with its commit. Thresholds marked *guess* rest on no measurement.

1. **Nothing else changes.** `history.json.gz`, `layers.npz` and `rivers.json` are byte-identical to the baseline. The lore with the `common` section, Common slots and their vocabulary removed equals the baseline's apart from the library version.
2. **Common comes from the history.** Rebuilt from the saved history and native slots alone, the source people, year, network and every Common form match the file, and the validator passes. Flipping one calque to a wrong word, and one kept name to a calque, is caught.
3. **Names split as intended.** Every place, house, realm, deity and famine has a Common slot. On each world, calques are 15–60% of place names (*guess*), and no opaque name is calqued.
4. **Variety.** Common names are unique within each world. Fallbacks take at most 10% of calques (*guess*), and no English word other than a head appears in more than 15% of calques (*guess*).
5. **No serious clash.** No Common name exactly matches a GeoNames place of 100,000 people or more, or an entry on the brand list.
6. **A real network.** On each world the network holds at least half the living households (*guess*), so Common is spoken, not only a convention.
7. **Cheap and repeatable.** Lore grows by at most 10% compressed (*guess*). Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, give identical bytes. Build time is reported roughly and blocks nothing.
8. **Swappable.** Redrawing every native place name of one people changes only its name and Common slots. Redrawing the Common words of every place changes only Common slots. The validator passes on both.

Reported as failure readouts even if every expectation holds:

1. the share of names calqued, kept and partial-calquable, by kind;
2. the ten most common Common names and English words on each world;
3. Common names matching smaller real places;
4. native names that are English words, and any that are offensive;
5. the speakers in each world that would say a place's native name rather than its Common name;
6. the source people chosen by the network rule, by most places founded and by most living households, where they differ;
7. calques that read badly, from the creator's reading.

Then the creator reads, from each world, twenty places in the reader's two-form display, one house, one realm, one famine and one pantheon.

## Questions for the creator

1. **What is Common in the world?** *Recommended:* the trade speech of the largest trade network, grown from the tongue of the people holding most of its households, rendered as English. A world with no real network keeps Common as a convention of the telling only. The alternatives are a founding people's tongue that spread, or the convention alone everywhere.
2. **Which names take a Common form first?** *Recommended:* places, houses, realms by kind and capital, deity epithets and famine values. Peoples and personal names stay native. Rivers, lakes and peaks wait for place-lore.
3. **How is a place's Common name built?** *Recommended:* calque a name only while it is transparent to its holders, and keep every opaque or foreign name native. Invented descriptive English bynames for settlements are left out, because they would bury the native layer and repeat. Descriptive compounds are reserved for unnamed features.
4. **Partial calques, a kept root with an English head (*Tzom Hill*)?** *Recommended:* not in the first increment. The trial counts how many names would take one.
5. **What English?** *Recommended:* plain modern words, one to three per meaning from a table the creator reviews, with closed compounds for settlements and open ones for features. Archaic elements (*-ton*, *-wick*) can mark fossils or kin tongues later.
6. **How does the reader show both forms?** *Recommended:* Common first and native in parentheses when they differ, native alone when kept, and a flag for native only.
7. **Who says which name?** *Recommended:* a speaker names its own people's places natively, and others' places in Common if it is on the network, else by the holder's native name. Claims stay by id; this governs rendering only.
8. **How are clashes with real places and brands checked?** *Recommended:* at trial time against GeoNames places of 100,000 or more and a short authored brand list, kept outside the repository. Only exact matches fail; smaller real places are accepted, as the convention expects.
9. **What about native names that happen to be English, such as Rain?** *Recommended:* keep them, as decided, and report them. Reject only offensive words, as a separate change, since it would change existing names.
10. **Where does it live?** *Recommended:* as library 6, appended after library 5, with a new `common_name` slot kind and a `common` section in `worldwright-lore/1`.
