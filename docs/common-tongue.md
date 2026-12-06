# Common tongue rendered as English · design notes

The creator decided that the shared tongue of a world is rendered as English, following the convention by which Tolkien wrote the Common Speech, Westron, as English. This note turns that decision into a proposal. The creator accepted the recommended answer to each of its [questions](#questions-for-the-creator) and added a filter for bad words in every language ([decided](#decided-by-the-creator)). Lore library 6 implements Common names and the multilingual word filter. The [frozen trial](#design-54-frozen) records the original expectations. [Design 54b](#design-54b) describes the current provider and its results.

## Decided by the creator

- **Common in the world:** the trade speech of the largest trade network, grown from the tongue of the people holding most of its households, rendered as English. A world with no real network keeps Common as a convention of the telling only.
- **Names first given a Common form:** places, houses, realms by kind and capital, deity epithets and famine values. Peoples and personal names stay native. Rivers, lakes and peaks wait for place-lore.
- **How a name is built:** a calque only while the name is transparent to its holders. Opaque and foreign names are kept native, and settlements get no invented English bynames. Descriptive compounds are reserved for unnamed features. Partial calques wait; the trial counts them.
- **English:** plain modern words, one to three per meaning from a table the creator reviews, closed compounds for settlements and open ones for features.
- **Reader:** the Common form first and the native form in parentheses when they differ, the native form alone when kept, and a flag for native only.
- **Speakers:** a speaker names its own people's places natively, others' in Common if its people is on the network, else by the holder's native name. Claims stay by id.
- **Clashes:** checked at trial time against GeoNames places of 100,000 people or more and a short authored brand list, kept outside the repository. Only exact matches fail.
- **Bad words, in every language:** part of the clash check. Common's English names and every generated native name are checked against offensive and vulgar words in English and the major real languages, and a native name that matches is redrawn ([bad words](#bad-words)). This replaces the earlier recommendation to leave offensive words for a later change. Harmless accidental English, such as the sky god Rain, is still kept.
- **Where it lives:** library 6, appended after library 5, with a new `common_name` slot kind and a `common` section in `worldwright-lore/1`.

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

## Bad words

The creator asked that bad words be handled in every language: a Common name, or a generated native name, that happens to spell an offensive or vulgar word in English or a major real language is caught.

### Prior work

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| LDNOOBW, Shutterstock's "List of Dirty, Naughty, Obscene, and Otherwise Bad Words" ([repo](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words), CC BY 4.0) | One plain-text file of words per language, 28 languages and Klingon, about 30 KB in all. Widely used to filter generated text. The last commit, `5faf2ba` of 2020-07-13, is the version proposed. The README says it is no longer maintained. | The word source, kept in the repository with its license and attribution, so the filter runs offline. | How many of its entries are in Latin letters, since names are spelled in Latin letters only. |
| LDNOOBW V2 ([dataset](https://huggingface.co/datasets/PeterGraebner/LDNOOBW_V2), revision `c6f1e76`) | An extension to about 75 languages, with leetspeak variants and a list of words questionable across languages. | Not used. It declares CC0, but it extends the CC BY original, so its declaration does not clear the original's attribution. Its added languages could be read later, with their own sources checked. | None for now. |
| HurtLex ([repo](https://github.com/valeriobasile/hurtlex); [paper](https://aclanthology.org/P19-2051/)) | A lexicon of hurtful words in over 50 languages, translated from an Italian lexicon, in conservative and inclusive levels. | Not used. Its words are mostly ordinary words with a hurtful sense, which would flag innocent names, and its license was not confirmed in this review. | None for now. |
| The Scunthorpe problem ([overview](https://en.wikipedia.org/wiki/Scunthorpe_problem)) | A filter that matches substrings blocks innocent words that contain a listed one. AOL's 1996 filter blocked the town of Scunthorpe. | Match short entries only as whole words. | How often long entries hit innocent names. |
| Filter modes: CleanSpeak's embeddable and exact matches, and ProfanityDetector's allow list ([repo](https://github.com/aaron-bond/ProfanityDetector), MIT); secondary, from a search summary | One rule is not right for every entry. Some match only as written, others also inside longer words, and an allow list clears known innocent words. | A per-length rule, and an allow list that starts empty. | None for now. |

### Design

- **The list.** LDNOOBW's language files at commit `5faf2ba` go in `worldwright/lore/badwords/`, unchanged, with its license and a notice that gives the source, the commit and what Worldwright uses. The filter's version is the commit and the hash of the files read. GeoNames and the brand list stay trial-time checks outside the repository.
- **Which entries count.** Each entry is lowercased and its accents removed. An entry that is then only the letters a–z is used. Entries with spaces or digits, or in other scripts, cannot match a name spelled in Latin letters, and are counted but not used. The build reports the used entries per language, so the record shows which major languages the filter covers. A language written in another script, such as Russian, Chinese or Hindi, is covered only as far as its file holds romanized entries.
- **What counts as a match.** A name is lowercased, its accents removed, and split into words at spaces and hyphens. A Common compound is also split into its English parts.
  - An entry of three letters or fewer matches only a whole word or a whole part.
  - An entry of four letters or more also matches inside a word. In a generated name an innocent containment costs only a redraw, so the long-entry rule errs toward catching. In Common names it can catch an innocent English word, the Scunthorpe problem, so an allow list, empty at first and reviewed by the creator, clears known innocent Common words.
- **What is checked.** Every native form a reader shows: each name's value in the told year and its `formed_as`, for places, peoples, figures, rulers, houses, realms and deities, and every daughter's cognate of a deity. Every Common form. A language's dictionary words are not names and are only reported.
- **Native names that match are redrawn.** A name draw already rejects a name that is taken or reads badly and tries again from the same seeded generator. A flagged name is rejected the same way, so the redraw is deterministic and changes only that slot. A redrawn name can take a value a later slot of the same uniqueness set would have drawn, which then draws again too. A deity's founding draw also rejects a name if the cognate any descendant people would say is flagged, since a cognate cannot be redrawn on its own.
- **Common forms that match** take the next English word for the same meaning, then a qualifier, and otherwise keep the native name.
- **Recording the change.** A `filter` section in the lore file gives the list, its commit, the hash of the files read, the used entries per language and the ids of the slots whose draw rejected a flagged name, with how many it rejected. It never stores the words themselves. Slots that changed only because a redrawn name took their earlier value are found by comparing with the baseline, and the record lists them with the trial. The validator scans every name and Common form and fails on any match.

## Risks and how each is checked

| Risk | Check |
| --- | --- |
| Bland, repetitive English: 11 heads and 13 qualifiers give few combinations, and *Oldtown* could fill a map | The uniqueness rule, the synonym table, and readouts of fallbacks, the most frequent English words and the top ten Common names per world |
| Clashes with well-known real places or brands (*Newcastle*, *Redwood*, *Ironwood*) | At trial time, compare every Common name with GeoNames places of 100,000 people or more and a short authored list of brands. An exact match fails, and matches with smaller places are reported. Most English-looking names match some small real place, which the convention accepts, as with Tolkien's *Bywater*. The data stays outside the repository. |
| Native names that spell English words by chance (*Rain*) | Kept, as the creator decided. Reported with a dictionary check, so a reader can tell *Rain* the god from rain. |
| Names that spell an offensive or vulgar word in English or another major language | The [bad-word filter](#bad-words) redraws native names and skips Common forms that match. Expectation 10 checks that none survives. |
| Common hides the generated languages | The reader shows both forms, and opaque names stay native. The readout reports the calque share. |
| English register clashes with native forms in one line | The creator reads samples from each world. |
| The network rule picks a minor people, or swings between seeds | Readout of the network's share of living households and of the people each of the three candidate rules picks. |
| Lore bytes change | Expectation 1 below. |

## Design 54, frozen

Frozen on the creator's answers, before any Common name or filter exists. Library 6 implements the first increment in `worldwright/lore/`: the `common` section and Common slots for places, houses, realms, deity epithets and famine values, and the bad-word filter with its `filter` section. Seeds 41 (cold), 9001 (tropical) and 9022 (arid), told in 1500 with supernatural none, built one at a time. The baseline is library 5 on main at `fdeba10` (design 52d), regenerated on that commit. Thresholds marked *guess* rest on no measurement.

1. **Nothing else changes.** `history.json.gz`, `layers.npz` and `rivers.json` are byte-identical to the baseline. The lore with the `common` and `filter` sections, Common slots and their vocabulary removed equals the baseline's, apart from the library version and the native slots the filter changed: those listed in `filter` and those whose earlier value a redrawn name took.
2. **Common comes from the history.** Rebuilt from the saved history and native slots alone, the source people, year, network and every Common form match the file, and the validator passes. Flipping one calque to a wrong word, and one kept name to a calque, is caught.
3. **Names split as intended.** Every place, house, realm, deity and famine has a Common slot. On each world, calques are 15–60% of place names (*guess*), and no opaque name is calqued.
4. **Variety.** Common names are unique within each world. Fallbacks take at most 10% of calques (*guess*), and no English word other than a head appears in more than 15% of calques (*guess*).
5. **No serious clash.** No Common name exactly matches a GeoNames place of 100,000 people or more, or an entry on the brand list.
6. **A real network.** On each world the network holds at least half the living households (*guess*), so Common is spoken, not only a convention.
7. **Repeatable and small.** Lore grows by at most 10% compressed (*guess*). Two rebuilds, and builds under `PYTHONHASHSEED` 1, 42, 12345 and random, give identical bytes. Timing is not measured.
8. **Swappable.** Redrawing every native place name of one people changes only its name and Common slots. Redrawing the Common words of every place changes only Common slots. The validator passes on both.
9. **Few names redrawn.** On each world the filter redraws at most 1% of native name slots (*guess*), and the names that change in total, cascades included, are at most twice the redrawn ones. The sky god Rain on 9022 is not redrawn.
10. **No flagged word survives.** A scan of every native name, `formed_as`, deity cognate and Common form on each world with the filter finds none. Planting a flagged word in one place name, one deity name and one Common name is caught by the validator.

Reported as failure readouts even if every expectation holds:

1. the share of names calqued, kept and partial-calquable, by kind;
2. the ten most common Common names and English words on each world;
3. Common names matching smaller real places;
4. native names that are English words;
5. names redrawn, by kind and by the length of the matching entry, and which languages' entries matched;
6. used entries per language, and the languages with no usable entry;
7. dictionary words that the filter would flag;
8. the speakers in each world that would say a place's native name rather than its Common name;
9. the source people chosen by the network rule, by most places founded and by most living households, where they differ;
10. calques that read badly, from the creator's reading.

Then the creator reads, from each world, twenty places in the reader's two-form display, one house, one realm, one famine and one pantheon.

## As built

Library 6, on generator 15 histories:

- **`worldwright/lore/common.py`** reads the network from the told year's census: living places joined by routes that carried food, ore, fuel or metal, grouped by connection, the group with the most households kept. Its source people holds the most households in it. Its year is that people's first `market_opened` or `city_emerged` there, else 0.
- **Transparency** is tested by re-forming the name in the told year: the place or house name its people would make from their present words for its meanings, joined by their grammar. A place must also still be held by its founding people. If the spelling equals the name, the name is transparent.
- **English words.** Place meanings have one or two English words each (`PLACE_WORDS`): *mount* or *peak*, *sea* or *shore*, *lake* or *water*, *river* or *water*, *marsh* or *fen*, *hill* or *knoll*, *wood* or *grove*, *hold*, *well* or *spring*, *field* or *meadow*, *town*, and one word for each qualifier. A house is *the* plus its quality and the plural of its emblem. A realm is *the Chiefdom*, *City*, *Kingdom* or *Empire of* its capital's Common name, by the capital's last recorded polity kind. A deity's epithet is its year-0 meaning, *the Old Sky Father*, or *the One of the Sun* for a name of the person affix. The table is for the creator to review.
- **Uniqueness and fallbacks.** Calqued places are taken in founding order, like native names. A place tries its English combinations in a seeded order keyed `common`, slot and generation, then a qualifier true of it before the calque, then keeps its native name. A calque may not equal any place's native name.
- **The filter** is `worldwright/lore/offensive.py`, with the lists in `worldwright/lore/badwords/` and their notice. `Names.draw`, which draws every place, people, figure, ruler, house and realm name, rejects a candidate whose aged or first form spells a listed word, as it rejects a taken name. The deity draw also rejects one whose cognate in any descendant people spells one. The lore file's `filter` section records the lists' commit and digest, the entries used and unusable per list, and the rejecting slots with their counts.
- **Swapping.** `build` takes `common_generation`, which redraws the English choice of every Common name, and `generation_of` takes `places:k{people}`, which redraws the place names of one founding people.
- **Reader.** `LoreFile.common`, `display` and `said_by`, and `--native`. A claim's places are named by the speaker rule.
- **Translator.** `python -m worldwright.lore.translate REGION common "text"` writes in Common's source tongue. Writing a Common place name as the target people's form is not built.
- **Validator.** `tests/check_lore.py` reads the network, source and year again from the history. It checks that every named thing has one Common slot, that a calque comes only from a transparent name and translates its meanings with the file's words, and that kept names are native and Common place names do not repeat. It scans every name and Common form against the lists with its own matcher.

## Design 54 results

Run on library 6 at commit `f1235c3`, against the baseline regenerated from a clean export of `fdeba10`. Seeds were built one at a time, without timing. Environment: Windows 11, Python 3.12.10, NumPy 2.2.6, SciPy 1.15.3. The scripts are in `experiments/common/`; `trial54.py` checks every expectation and readout. The worlds, logs and samples are in `runs/common54/`. GeoNames `cities15000` and the brand list (32 authored entries) were used only there and are not in the repository. The full numbers are in the [research record](research/record.md#lore).

*Result: the filter and the build hold, but Common is thinner than expected.* Five expectations failed on every world, and three failed on some.

| | 41 | 9001 | 9022 |
| --- | --- | --- | --- |
| 1. Nothing else changes | Held, with cascades | Held, with cascades | Held, with cascades |
| 2. Common comes from the history | Held | Held | Held |
| 3. Calques 15–60% of places | **9.4%** | **5.1%** | **5.3%** |
| 4. Fallbacks ≤ 10% of calques | **25.6%** | **31.2%** | **30.5%** |
| 4. Top non-head word ≤ 15% | **green 21.5%** | **green 37.5%** | **north 23.6%** |
| 5. No exact clash with a big city or brand | **Fuji, Dokri, Chengde** | Held | **Norman, Miri, Mito, Fuji** |
| 6. Network ≥ 50% of households | 94.0% | 78.8% | **18.2%** |
| 7. Lore ≤ +10% compressed | **+19.3%** | **+16.8%** | **+16.4%** |
| 7. Identical bytes | Held | Held | Held |
| 8. One people's redraw stays in its slots | **1 famine slot outside** | **2 places, 1 famine outside** | **1 place outside** |
| 8. Common-words redraw stays in Common slots | Held | Held | Held |
| 9. Names redrawn ≤ 1% | **1.13%** (17 of 1,505) | **1.45%** (24 of 1,650) | 0.67% (13 of 1,945) |
| 9. Changed ≤ 2 × redrawn | 24 ≤ 34 | **51 > 48** | 18 ≤ 26 |
| 9. Rain kept on 9022 | | | Held |
| 10. No flagged word survives; plants caught | Held | Held | Held |

- *1. Nothing else changes.* History, layers and rivers were byte-identical, and every other section equalled the baseline. The native slots that changed were those the filter redrew, those whose earlier value a redrawn name took, and those that mention a changed name. On 9001 the last group includes 17 deity cognates of one redrawn god. The frozen wording did not foresee that third group.
- *3. Few names are still transparent in 1500.* Sound change since founding makes most names opaque, and many places changed hands. Between 315 and 413 kept names per world would take a partial calque (readout 1). No opaque name was calqued.
- *4. Fallbacks and repetition.* With few transparent names, the qualifiers *green*, *east*, *west*, *north* and *south* recur. The synonym and qualifier fallbacks were used for a quarter to a third of calques. A native name was kept as a last resort 3, 0 and 4 times.
- *5. Every clash is a kept native name.* *Fuji*, *Norman* and the rest are generated names, kept because they are opaque. They were the same before library 6. No calque matched a city of 100,000 or more, or a brand.
- *6. 9022's network is small.* It holds 86 places and 18.2% of households, so Common is spoken there but by a minority. Its source people (3) is not the world's largest (2).
- *8. Redrawing one people's place names reaches one to three slots outside them.* A famine is named after a place. A place of another people can take a name the redraw freed, or lose one it now draws.
- *9. Two readings of "redrawn".* `filter.rejected` lists 26, 36 and 21 slots. Some of those rejected a flagged candidate that the baseline had already skipped as taken, so their names did not change. The slots actually renamed are 17, 24 and 13, the counts in the table. Under the listed count, 9022 fails the 1% limit (1.08%) and 9001 holds the cascade limit (51 ≤ 72). Matches were in the German, English, Hindi, Hungarian, Finnish, Czech, Polish, French, Spanish and Filipino lists, all from entries of four letters or more.
- *10.* The checker's independent matcher found no flagged name, `formed_as`, cognate or Common form on any world. A planted word in a place name, a deity name and a Common name was caught each time.

Readouts:

1. Places calqued and kept: 79 and 757 on 41, 48 and 889 on 9001, 55 and 980 on 9022. Houses calqued and kept: 34 and 12, 40 and 7, 42 and 18. Every realm took its kind, and every deity and famine an epithet.
2. Every Common name is unique. The most frequent English words are *green*, *east*, *west* and *town* on 41; *green*, *town*, *south* and *west* on 9001; *north*, *town*, *west* and *south* on 9022.
3. Common names matching smaller real places include *Eastlake*, *Westlake*, *Greenwood*, *Eastwood*, *Southlake* and *Southsea*, and kept names such as *Terme*, *Tire* and *Pirna*. The convention accepts these.
4. Native names that are English words: none on 41, *Life* on 9001, *Rain* (twice, a god and its cognate) on 9022.
5. Redrawn by kind: on 41, 9 places and 17 rulers; on 9001, 11 places, 13 houses, 6 rulers, 3 realms, 2 figures and 1 deity; on 9022, 17 places, 2 rulers, 1 figure and 1 deity.
6. Of the 28 lists, 22 have usable entries. The Arabic, Persian, Korean, Thai, Chinese and Klingon lists are in other scripts and cover nothing. Japanese has 2 usable entries and Russian 37.
7. Dictionary words the filter would flag: 4, 11 and 5. Among them are one people's words for *gold*, *iron*, *day* and *hold*. They are reported, not changed.
8. Of claim references to calqued places, 34 of 35, 17 of 19 and 15 of 16 are said natively, because the speaker is mostly the place's own people.
9. The source people by network, by most places founded and by most living households: 0, 3, 0 on 41; 1, 2, 1 on 9001; 3, 2, 2 on 9022.
10. Calques that read badly await the creator's reading. Candidates: qualifier fallbacks such as *Green Southtown* and *North Greentown*.

The creator's samples are in `runs/common54/samples-{seed}.txt`. Each holds twenty places in the two-form display, one house, one realm, one famine and one pantheon, for example *Copperwood (Norchup)*, *Westknoll (Thirbir)*, *the Songs (Vaihauchir)*, *the Chiefdom of Northriver (Vroviwrai)*, and *Feltei, the One of the Cloud*.

*Learned:* the filter is cheap and repeatable. It renamed about 1% of names, and no flagged form survived. Transparency in 1500 is rare, so a calque-only Common leaves most of the map native and leans on a few qualifiers. *For the creator:*

- whether to add partial calques (*Tzom Hill*);
- whether to widen the English table;
- whether a network of 18% should still carry a spoken Common;
- whether "only its slots" should allow cascades and famine references;
- whether kept native names that match real cities should be redrawn.

## Design 54b

The creator answered design 54's questions:

1. Half-translated names are allowed.
2. The English table is widened with words drawn from each place's own geography and history. *green* and the directions are a last resort.
3. Common stays, even on a small network. English need only be one of the world's languages.
4. The ripple of a redraw is allowed, but a compound name is built from ids. A famine, realm or other compound stores the place's id and is rendered from the name slots, so no renamed place is baked in. History and lore hold structured ids that are rendered into prose, not stored prose.
5. Native names that match real places are not redrawn. Bad words still are.
6. Lore size growth is not a concern for the prototype.

As built (provider `common-en-v2`, famine names `epithets-v4`):

- **Half-translated names.** A living place whose native name means a feature, other than *town*, but is no longer transparent keeps the name and adds the feature in English: *Mibourde Brook (Mibourde)*. Its head word is drawn from the feature's English words.
- **Wider table.** Each feature has three or four English words, such as *mere* and *pool* for a lake, *holt* and *shaw* for a wood, and *stead* and *ton* for a town. A calque that collides tries every combination of words. It then tries qualifiers true of the place. The name's own facts come first, such as *old*, *high*, *copper* and *iron*. Next come English-only words from its ground and history (`EXTRA`): *upper*, *lower*, *market*, *royal*, *great*, *little* and *dry*. Last are *green* and the four directions.
- **Rendered from ids.** A slot made from another name has a null `value` and a `pattern`. `{of}` is its native slot, and `{place}` or `{capital}` is a place by id, named in Common in a Common slot. This covers kept and half-translated Common names, Common realms, deities and famines, and the native famine name. `common.render` and the reader's `LoreFile.text` fill a pattern. The checker checks patterns and roles, and scans rendered text for bad words.
- **Real-place matches** were never redrawn, so nothing changed for answer 5.

*Result,* at this entry's commit on generator 16 histories (main merged), seeds built one at a time without timing. The scripts are `experiments/common/trial54b.py`, and the outputs are in `runs/common54b/`.

| | 41 | 9001 | 9022 |
| --- | --- | --- | --- |
| Places calqued, half-translated, kept | 88, 296, 463 | 46, 417, 456 | 63, 423, 556 |
| Places with English in their Common name | 45.3% | 50.4% | 46.6% |
| Calques by synonym, by qualifier | 15, 1 (18.2%) | 8, 0 (17.4%) | 14, 0 (22.2%) |
| Most frequent non-head word in calques | green 18.2% | green 30.4% | west 23.8% |
| Slots in `filter.rejected` | 20 | 30 | 25 |
| One people's place redraw: other places; other slots | 0; none | 2; none | 1; none |

- Every world passed the 151 tests, ruff, `check_region` and `check_lore`, with no flagged word.
- Builds under `PYTHONHASHSEED` 1, 42, 12345 and random gave the generator's lore bytes.
- A people's redraw now changes no famine, realm or Common slot outside its own places. The 1–2 other places are the allowed ripple of the uniqueness set.
- *green* and the directions still lead calques, because they translate the native names' own meanings. As fallbacks they were used once.

*Where lore still stores rendered text,* as a next step:

- a ruler's `value` joins its name and epithet;
- calque and house values are their English words joined, though `words` holds the structure.

Native names, `formed_as` and deity cognates are each a name's own entry in the map.

## Questions for the creator

Answered: the creator accepted each recommended answer, with the bad-word addition to answers 8 and 9 ([decided](#decided-by-the-creator)).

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
