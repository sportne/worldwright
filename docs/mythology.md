# Mythology before year 0 · design proposal

The creator's direction: "I do think we probably need some mythology that precedes the world start." The [modular lore notes](modular-lore.md) record the earlier decision: myth comes only from the history, as aged accounts of real events, in contrast with Dwarf Fortress, which generates a creation myth first. This note proposes how to revise that decision. It surveys prior work and measures what a saved world holds at year 0. It then proposes myths for each people in a new lore library, lists questions for the creator and freezes a first trial, design 52. The creator approved the proposal with the recommended answers to its nine questions (see [Decided by the creator](#decided-by-the-creator)). Lore library 5 implements the minimum first increment ([as built](#as-built)). Design 52 held seven of its eight expectations ([record](research/record.md#lore)). Expectation 3 failed on its sea clause: on 9022 and 9001, 3 and 5 daughter peoples whose refuges miss the sea keep their parent's *raised from the salt waters*, with no place. The creator approved three fixes ([after design 52](#after-design-52)), and design 52b applies them. Design 52c corrects two within what was approved: small fixed weights with even draws, and blame resting only on a people's own holy place. Design 52d widened the evidence for a people's lapse before disaster. The samples in the proposal sections are observations of saved regions made before the generator existed.

## The decision under revision

*Recorded:* "Worldwright derives myth from a history already simulated, so geography and history never depend on lore" (prior-work row on Dwarf Fortress), and under supernatural none "Myths are aged accounts of real events" (euhemerism). That reasoning protected one invariant: lore never changes geography or a historical outcome.

*Proposed revision:* myth has two sources, and neither steers the world.

1. **A primordial frame.** At year 0 each founding people already holds a creation myth and an origin myth. They are built from what exists at year 0: the land around the people's founding site, read from `layers.npz`, and the founding itself, read from the history. Daughter peoples inherit their parent's myths and change them where they split off.
2. **Aged accounts.** Real events, retold over centuries, drift towards origin time and heroes (Vansina), as already planned for [claims that age](backlog.md#lore-and-exploration). The primordial frame gives them somewhere to drift to.

Myth comes before history *in the world's own time*, not in the generator's order. Lore is still built after the history is saved, from the saved files. A myth set at year 0 may read only what existed at year 0, a daughter's myth only what existed when the daughter split off, and the trial tests this by building myths from truncated histories (expectation 2). Geography and history stay byte-identical, and myth lives in the lore library. This keeps the invariant the old decision protected and drops only its conclusion that myth needs history as its sole source. The Dwarf Fortress contrast survives in a narrower form. Its planned myth generator builds a world's cosmology first and lets it shape the land. Here the land comes first, and the myth reads the world's first day.

## Prior work

Checked on 2026-12-06. "Secondary" marks a source known only from reviews, wikis or summaries. The Dwarf Fortress wiki refused automated fetches, so its facts come from search extracts of its pages.

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Dwarf Fortress: deities, spheres and the myth generator ([GDC 2016 talk](https://gdcvault.com/play/1023372/Practices-in-Procedural), [Sphere](https://dwarffortresswiki.org/index.php/Sphere), [Religion](https://dwarffortresswiki.org/index.php/Religion), [Myth & Magic announcement](https://www.gamespress.com/A-new-major-update-to-celebrate-Dwarf-Fortress-20th-anniversary)); secondary | In the shipped game, world generation gives deities one or two spheres. They gain related spheres but never a precluded one: death goes with war and disease, never with healing. Civilizations pick deities by preferred spheres, and temples rise where a sect is large enough. Adams showed a prototype myth generator in 2016 that builds a creation story from modular text files, whose parts become the world: a cosmic egg's fragments become continents, a god's blood quickens a forest. Myth & Magic, announced for November 2026, derives magic from each world's cosmology. Neither ties deities to particular geography, and no per-civilization creation myth was found in a released version. | Spheres with friend and preclusion rules, for deity portfolios that are varied but coherent. The reverse of Adams's direction: myth names features that already exist instead of making them. | Whether spheres taken from a homeland's features give portfolios a reader finds coherent. |
| Grinblat and Bucklew, sultan histories in Caves of Qud ([paper](https://pcgworkshop.com/archive/grinblat2017subverting.pdf), [GDC 2018](https://gamedeveloper.com/design/video-procedurally-generating-history-in-i-caves-of-qud-i-), [shrines](https://wiki.cavesofqud.com/wiki/Sultan_shrine)) | Five sultans, each with a birth region and a *domain*, such as ice, glass or stars, live events drawn without causal logic. A grammar writes each event as a gospel and invents its cause from the current state. Domains recur in nearly every gospel and tie a life together. Places a sultan visited become historic sites with relics, and shrines and cults show the gospels. Gospels in conflicting voices are listed as future work, not built. | A myth's spheres as a thread through its episodes. Meaning supplied after the event from existing state, which is how later lore reads disasters through a covenant. Myth bound to located sites. | None beyond the trial: our events are simulated, not drawn for the myth. |
| Ultima Ratio Regum ([2016 paper](https://pcgworkshop.com/archive/johnson2016procedural.pdf), [religions, 2024](https://www.markrjohnsongames.com/2024/04/28/ultima-ratio-regum-0-11-update-16-finishing-religions/)) | Each world has religions of several guaranteed kinds, with ranks, prayers, a holy colour, statues and relics; altar details are secondary. Each culture keeps references drawn from the climate, terrain, plants and animals around its capital, which its names and speech use. | A people's imagery from its homeland's environment, as the paper's cultures take theirs from around the capital. Beliefs need material signs a reader can recognise, such as a holy place's form. | Whether homeland imagery keeps five myths on one world distinct. |
| Azgaar's religions generator ([code](https://github.com/Azgaar/Fantasy-Map-Generator/blob/2f7c7742e2bb2058bb58a3535bc195c5acc32412/src/model/society/religions-generator.ts), MIT, read at 2f7c774) | Every culture gets a folk religion, shared by cultures of one ancestry. Organised religions start at large towns and spread by a weighted flood fill over biome, routes and water. Heresies split off and keep the parent's deity. Deity names join a culture's name base to a patterned epithet. Nothing is derived from terrain. | Precedent for a daughter keeping its parent's deity, and for folk belief following descent rather than spreading. Ideas only; no code copied. | None for now. Spread by conquest is a later increment. |
| Witzel, *The Origins of the World's Mythologies* (2012); reviews by [Allen](https://test-anthro.web.ox.ac.uk/sites/default/files/anthro/documents/media/jaso6_1_2014_99_103.pdf) and [Thompson](https://scholarworks.iu.edu/journals/index.php/jfrr/article/view/38998); secondary | Classifies mythologies in a family tree. *Laurasian* myths share one storyline from creation through generations of gods, the slaying of a dragon, a flood and the start of local history to an end. *Gondwana* myths take the world for granted and tell where people came from. Reviewers object that universals, independent invention and diffusion compete with a common origin, that the scholarship is dated, and that Gondwana is defined by what it lacks. | A storyline as an ordered list of optional slots, and myths inherited along a tree. *The world always was* as a motif in its own right, without the value judgement. | Whether one slot order reads well for every people. |
| Thompson, *Motif-Index of Folk-Literature* ([overview](https://en.wikipedia.org/wiki/Motif-Index_of_Folk-Literature), [Wikisource](https://en.wikisource.org/wiki/Motif-Index_of_Folk-Literature/Volume_1)) | Section A orders mythological motifs: the creator (A0–99), gods (A100–499), cosmogony and cosmology (A600–899), topographical features (A900–999), world calamities (A1000–1099), and human origins with the origin of tribes (A1200–1699). Wikisource marks it public domain in the United States only, for lack of renewal; elsewhere it may stay protected until about 2046. | A checklist for an original motif catalogue, cited by number range only. No text is copied. | Which ranges the first catalogue covers. |
| Lévi-Strauss, "The Structural Study of Myth" (1955, [DOI](https://doi.org/10.2307/536768)); *The Way of the Masks*, [reviewed by Bloch](https://www.lrb.co.uk/v05/n08/maurice-bloch/pairs) | A myth is bundles of relations around oppositions it mediates. Between neighbouring peoples a myth or mask may look wholly different and yet be a systematic inversion: the Salish and Kwakiutl masks invert each other feature by feature. *Mythologiques* traces such transformations across the Americas (secondary). | Daughter myths as transformations of their parent's: roles swapped, values inverted, an episode recast on another feature. | Whether rule-driven transformations read as kin rather than as noise. |
| Landscape in creation myths: [Tiamat and Abzu](https://en.wikipedia.org/wiki/Tiamat), [Benben](https://en.wikipedia.org/wiki/Benben), [sipapu](https://en.wikipedia.org/wiki/Sipapu), [songlines](https://en.wikipedia.org/wiki/Songline); secondary | In Mesopotamia salt sea and fresh groundwater mingle at the beginning, which has been linked to springs rising through the Gulf's salt water. Heliopolis tells of a mound rising from the primordial waters. Hopi emergence passes through the sipapu, placed in the Grand Canyon and copied in every kiva floor. Songlines are ancestral journeys sung as sequences of landmarks, usable as maps. | A cosmogony's first things from the homeland's own features, and an origin journey as a sequence of real landmarks. | Which features of our layers read as primordial. |
| Malinowski, *Myth in Primitive Psychology* (1926, [text](https://rcin.org.pl/ifis//Content/31582/PDF/WA004_20187_U6900_Malinowski-Myth.pdf)); [Aztlán](https://en.wikipedia.org/wiki/Aztl%C3%A1n) | Myth is a charter for present practice. Trobriand subclans emerged from local holes, springs or stone heaps, which gives them title to the land. A subclan on land with no emergence myth of its own is covered by adjusted legends that "cover certain inconsistencies created by historical events". The Mexica journey from Chicomoztoc ends where an eagle on a cactus marks the lake. | Emergence at a real place as a claim to land, which the record can contradict for a daughter (`here_from_the_first`). A journey ending at a sign, with the sign a real feature. | Whether charter claims are both true and false often enough to matter. |
| Geomythology ([overview](https://en.wikipedia.org/wiki/Geomythology), [Crater Lake](https://en.wikipedia.org/wiki/Crater_Lake), [Giant's Causeway](https://en.wikipedia.org/wiki/Giant%27s_Causeway), [Black Sea deluge](https://en.wikipedia.org/wiki/Black_Sea_deluge_hypothesis)); secondary | Vitaliano (1968) separates folk explanations of a landform from garbled memories of real events. Klamath accounts of a battle between Llao and Skell match the collapse of Mount Mazama. The Giant's Causeway is explained as a giant's broken road. A flood behind Noah's has been proposed for the Black Sea, and disputed. | Two hooks: a landform explained by an episode, which the first increment uses, and a remembered event turned into myth, which is the aged-claims source. | None for the first kind. The second waits for claims that age. |
| Euhemerism and Vansina (in the [modular lore notes](modular-lore.md#prior-work)); [Hopi History Project](https://open.uapress.arizona.edu/read/footprints-of-hopi-history-hopihiniwtiput-kukveni-at/section/e8479187-5d48-4cef-85f8-e609f5d41d39) | Gods as remembered rulers. Oral tradition keeps a detailed recent past and an origin time, with a floating gap between them that moves forward with the generations. A Hopi study applying Vansina found none of its traditions in his timeless past. | The second source of myth, kept: events older than the gap fold into the origin time that the primordial myth supplies. | Fusion rules, with claims that age. |

## What the current record offers

*Observed* on seeds 9022 (arid), 9001 (tropical) and 41 (cold), generated at 9e1e01e (generator 15, library 4) with `python -m worldwright generate --seed N --output runs/mythology/N --no-open`. Histories and lore were byte-identical to design 51c's recorded hashes (history `fa05fca8…`, `a6aacf65…`, `78e89f35…`; lore `02cd14a7…`, `656b4365…`, `6c48be18…`). The throwaway scripts are in the untracked `experiments/mythology/` (`year0.py`, `covenants.py`, `daughters.py`) and their output in `runs/mythology/`. A homeland here means the land within 25 km of a founding site. One cell is 1 km.

**Year 0.**

- Each world has exactly five founding groups of 12 households, placed at year 0 by the `founders` draw at open sites with a lake or river nearby. The history records their sites (`geography.founders`, five `settlement_founded` events at year 0 with cause `founding cohort`) and a census in year 0. It records no homeland outside the region, no route and nothing before year 0. A people's origin before year 0 is therefore unsupported by definition, and its homeland is its founding site.
- Every one of the 15 homelands has a lake and a river within 25 km, because founders require water. A water motif would fit every people and distinguish none.
- Other features vary within a world. The sea is within 25 km of 3, 2 and 0 of the five homelands. The highest land within 25 km stands 310–1,672 m above the founding site on 9022, 182–1,283 m on 9001 and 188–1,251 m on 41. No homeland holds its region's highest point: those are at 2,548, 2,730 and 2,712 m, outside every homeland.
- Climate shows at the founding sites. On the arid world two homelands are dry (moisture ratio 0.30 and 0.42, against 0.86–1.01), and no homeland is desert: land is savanna, steppe and grassland. On the tropical world three are rainforest with moisture 2.4–2.9, and one is dry steppe at 0.68. On the cold world annual means are −3.0, 3.7, 5.8, 8.1 and 9.2 °C, and the coldest homeland is taiga with sparse alpine ground nearby. `layers.npz` holds annual values only, so winter must be inferred from the annual mean.
- The first recorded journey is the first daughter villages, 7–23 km from the founding site, mostly in years 80–260. On 41, people 1 stayed a single village until 810. These belong to the history and its founding-lineage lore, not to myth.

**Peoples.**

- 33, 47 and 11 peoples in all: the five founding peoples and 28, 42 and 6 refuge peoples. The `peoples` table gives each refuge people its parent (`people_fled`), the place it fled and its year, 700–1490. All but two are daughters of a founding people; the two are granddaughters, on 9001.
- Refuges lie 21–171 km from the parent's homeland, a median of 62–75 km, so a parent's sacred places almost never lie in a daughter's homeland. Feature types change across the split. On 9001, 15 of 42 refuges lost the parent's sea and 23 gained high ground, since refuges sit on marginal ground. On 9022, 10 of 28 lost the parent's high relief and 8 gained a sea.
- Few daughters survive. Peoples living in 1500 number 8, 8 and 5: all 15 founding peoples, and 3, 3 and 0 refuge peoples. One founding people on 9022 had 19 daughter peoples, of which one still lives.

**What a covenant could be judged against.** All 15 founding peoples live in 1500 and 14 still hold their founding site. Candidate promises, judged by 1500 for each founding people:

| Promise | 9022 | 9001 | 41 | Kept, all 15 |
| --- | --- | --- | --- | --- |
| The founding site never in another's polity at a census | 2 of 5 kept | 1 of 5 | 3 of 5 | 6 |
| No deaths from hunger within 25 km of it | 3 of 5 | 0 of 5 | 0 of 5 | 3 |
| The founding site spared in the great plague's decade | 5 of 5 | 0 of 5 | 1 of 5 | 6 |
| The founding site never abandoned | 5 of 5 | 5 of 5 | 4 of 5 | 14 |
| The founding site never raided | 5 of 5 | 5 of 5 | 4 of 5 | 14 |

Only the first is both kept and broken on every world. The great plague of 630 on the arid world reached none of its founding sites, and on the other two it reached nearly all.

**What later lore could read through a myth.** Library 4 already sifts the events a myth would interpret: great dyings (3, 12 and 12 per world), regional famines (4, 5, 2), conquests and liberations (12 each), refuge origins (29, 43, 6) and royal houses (12). It places holy entities whose power is belief: royal barrows, founders' tombs, inauguration stones, victory chapels and cairns of the fallen, 19, 18 and 22 per world. The lore files are 127, 125 and 102 KB compressed, with 71, 95 and 32 figures.

**What is missing.** Nothing in the record is a belief, a deity or a named landform. Lakes and rivers have ids in the saved files, peaks have none, and nothing has a name. The vocabulary of each language has *god*, *spirit*, *oath*, *song*, *gift* and the sky, earth and life words a myth needs, and a figure-name pattern (`names.person_name`) that joins meaningful words in a given year.

## Proposal

Record nothing new in the history. Library 5 adds a `myths` section to the lore file, deities as figures and sacred places as entities, and three claim predicates. Generator 15 stays as it is.

### What a myth is

A myth belongs to one people and is a short ordered list of episodes. Each episode applies one motif from an authored catalogue, binds roles to deity figures, and may be anchored at a real cell. Episodes follow a fixed order after Witzel's Laurasian storyline, with any part allowed to be absent:

1. **Beginning** (a creation myth only). How the world came to be: raised from the waters, fetched up from the bottom of a lake by a diving animal, made from the body of a first being, parted from a joined sky and earth, thawed from ice, baked from mud by the sun, or grown from a first tree. One more motif, *the world always was*, gives a Gondwana-type myth with no creation at all.
2. **Shaping.** Why the homeland's land is as it is, one episode per salient feature: the peak where a god stood or the pillar holding up the sky, the river as a god's path or tears, the lake as a footprint or an eye, the sea as salt of mourning, the marsh as unfinished land, dry ground as the scar of a quarrel. These are aetiological legends, like the giant's road told of the Giant's Causeway.
3. **People.** Where the people came from: shaped from clay, born from a tree, risen from the lake or river, climbed out of the ground on the mountain, come down from the sky, or descended from an animal ancestor chosen from the homeland's life (deer, bear, wolf, fish, horse, cattle).
4. **Journey** (the origin myth). Either autochthony, in which the people were always at the founding site, or an arrival from beyond the region along a real path that ends there, with a sign that marked the place, as the Mexica's eagle marked theirs. A daughter's journey is its recorded flight.
5. **Gift.** What the gods gave the people to live on: fish, herds or grain, after the founding site's fields, water and grazing in the layers.
6. **Covenant.** A promise and a duty, such as "no stranger will rule the first hearth while its fire is kept". The promise is judged at the end of the history. The duty is what the people blames when the promise fails.

Motifs are authored in the repository as data, in original wording. Thompson's motif index serves as a checklist of what a catalogue should cover, cited by number range only. The first catalogue needs about 30 motifs.

### Building a founding people's myths

The builder reads only year-0 facts: the five founding sites, the layers, the year-0 census and the five founding events.

1. **Homeland facts.** For each founding site: sea, lake and river within 25 km, the highest land and its relief, temperature, moisture, biome shares (forest, grass, marsh, alpine, desert) and the nearest region edge.
2. **Salience by rarity.** Each fact is ranked by how few of the world's five homelands share it, ties in a fixed order. This is the rule that names famines and picks ruler epithets. Every homeland has a lake and a river, so water ranks last, and the arid world's two dry homelands rank dryness first. The highest-ranked facts choose the shaping episodes and weight the beginning and people motifs.
3. **Eligibility.** Each motif declares requirements, as modules do. A sea motif needs the sea within 25 km or on the journey, ice needs an annual mean below 6 °C or alpine ground, sun-baked mud needs moisture below 0.5, and a first tree needs forest. A seeded draw picks among eligible motifs, weighted by salience.
4. **Anchors.** An anchored episode binds a cell where its requirement holds: the highest land within 25 km for a peak, the nearest lake cell, the river cell with the largest drainage within 25 km, the shore. An arrival from beyond follows the least-cost path from the region edge or the sea to the founding site, using the travel costs in `worldwright/travel.py`. Each feature it crosses can anchor a resting place.
5. **Deities.** Each myth names three to five deities, each with one or two spheres taken from its episodes: sky, earth, water, sea, sun, storm, fire, a peak, the forest, death or hunger. Spheres follow friend and preclusion rules after Dwarf Fortress's, so death may go with hunger but never with a gift of plenty. A myth with no beginning may have only ancestors and spirits of place.

### Deities and sacred places

- **Deities are figures** in the existing `figures` table, with role `deity`, their people, their spheres and a name slot. They are the first figures with no historical record behind them, apart from modules' invented founders. They are cited as `figure:fN`, so claims and entities can refer to them.
- **Sacred places are entities** with a cell, a kind (`creation_peak`, `first_water`, `emergence_place`, `landing`, `resting_stone`, `sign_place`), the episode they anchor and the deity they belong to. They are marked `holy` like library 4's barrows and chapels, and with supernatural none their power is belief. Each myth gives one to three, so a world gains about 15 at its founding homelands, plus those its daughters re-anchor.
- **Kept or forgotten.** A sacred place is *kept* if a living place of its people lies within 10 km of it in 1500. Otherwise it is *forgotten*: a holy hill with no keeper, a find for an explorer, like library 4's ruins. Several peoples can hold one cell sacred, which gives a later increment contested holy ground.
- **Library 4's holy places.** A later increment may dedicate each barrow, tomb, stone or chapel to a deity of the people at its place. The links go in the myth section, not in library 4's records, so the existing entities stay unchanged.

### Names

Names come from provider `tongues-v2`, drawn after every name library 4 draws, so no existing name changes.

- A deity's name is formed in its people's language at year 0, or in the year a daughter coins a new deity, by the figure-name pattern restricted to words of its spheres: sky with father, earth with mother, storm with the person affix, a peak's word with old. Its meaning is recorded, as for every figure.
- The name then ages with the language, as a place name does, and keeps its year-0 form as its old name. After 1,500 years a name that once read "sky father" is worn and opaque. That is what happened to the names descended from the reconstructed sky-father deity of Indo-European.
- A daughter inherits each deity it keeps with the name as its parent spoke it in the split year. The daughter's own sound changes then apply, so related peoples have cognate gods by construction. Unrelated peoples' deity names never repeat within a world. Cognates are exempt from the rule that figure names do not repeat.
- A sacred place is named by its feature's word and its deity's name in the language of the year it was hallowed. Peaks, lakes and rivers thus gain their first names. Myth names some of the landmarks that [place-lore](backlog.md#lore-and-exploration) needs, but not all of them.

### Daughter peoples

A daughter's myths are its parent's myths as they stood in its birth year, changed by dated transformations, as a daughter language is its parent's words after dated sound changes. Lévi-Strauss observed that a myth transforms where it crosses a boundary, and the boundaries here are measured: on 9001, 15 of 42 refuges lost the parent's sea and 23 gained high ground. The transformations apply by rule, from the refuge's land and the recorded flight, with a seeded choice where several fit:

- **Re-anchor.** An anchored episode moves to a like feature in the refuge's homeland, so the creation peak becomes the refuge's hill. If the refuge has no like feature, the episode is dropped, or recast on a feature it does have.
- **Add the flight.** The daughter's origin myth gains its recorded flight as its journey: the raid that drove it out, the place it fled and the refuge, from the `refuge_origin` situation. This is the one journey in the myths that the record can judge.
- **Promote or demote.** The deity whose sphere matches the refuge's most salient fact becomes chief. A deity whose sphere has no anchor there fades to a spirit.
- **Invert**, where the history supports it: if the daughter fled a raid by its own parent people, the parent's chief deity may be recast as the one who cast them out.

Each change is dated to the daughter's birth year and refers to the parent myth. A granddaughter applies the same rules again. Myths do not otherwise change within a people in this proposal. Change over time waits for claims that age.

### Reading later events through myth

Later lore interprets events through the myths of the people telling them, told in 1500 like every claim:

- **A covenant kept or broken.** The people claims its covenant held (`covenant_kept`), judged from the record over the whole history. The promises are those measured above. The covenant is drawn at year 0 without looking ahead: the builder must not choose a covenant because it will hold.
- **Disaster as punishment.** When a great dying, regional famine or conquest breaks a living people's covenant, the people says it came because the duty lapsed (`punished_for`). The premise, that the duty had lapsed before the disaster, is judged from the record. Duties are "keep the first hearth inhabited", "take no lord" (the founding site under no other polity) and "keep the holy place" (a place of the people within 10 km of it). With supernatural none, the claim is *false* if its premise is false and *unsupported* otherwise. A claim that the gods caused something is never *true*.
- **Here from the first.** A people says it has lived in its homeland since the beginning (`here_from_the_first`). This is true for a founding people at its founding site, since the record begins with it there. It is false for a daughter that re-anchored an emergence episode at its refuge, since the record dates its arrival. That is Malinowski's charter: the myth backs a present claim to land, and the record can contradict it.
- **Later increments:** a conquest as a fulfilled prophecy, where a year-0 omen with a vague condition, such as "a people from the sunrise will rule the river", is sifted against the conquests that followed; a spring made holy by a creation episode drawing a later holy well; a borrowed or merged deity after conquest, like a borrowed word.

### Fit with the existing lore

- **Supernatural none.** Myth is belief. Nothing in a myth about the time before year 0 is ever marked true, and a sacred place's power is belief, as with library 4's holy places. Under magical realism a kept sacred place could later carry one local unexplained fact. Under high, a myth episode could become a fact, such as a dry land that really is the scar of a quarrel among gods. That needs a decision on whose myth is true (question 9).
- **Claims and speakers.** Every myth claim needs a living speaker, as now. A myth belongs to its people. A people extinct by 1500 tells nothing, but its myth stays in the file, marked lost unless a living daughter carries an inherited form, because its daughters' myths must stay traceable to it. On the trial worlds 25, 39 and 6 of 33, 47 and 11 peoples are extinct.
- **Holy places.** Sacred places join library 4's holy entities, and with the dedications above the two kinds share one belief system per people.
- **Claims that age.** The myth is the origin time that aged claims drift into. When claims age, a royal founder 300 years gone may be told as a deity's child, and the first daughter villages may fuse with the origin journey. Taboo names and deity names turned into words would give the "myth-driven words" that the [language notes](languages.md) defer. None of this is in the first increment, but the myth record keeps ids so that later claims can cite episodes and deities.

### Output

A `myths` section in `lore.json.gz`, one record per people that ever lived:

- `id`, `people`, `kind` (`creation`, `origin`), `born` (0 or the daughter's year), `parent` (the parent's myth), `changes` (dated transformations), `told` (`living` or `lost`), and `episodes`.
- Each episode has a motif, an order, roles bound to deity figures, an optional anchor (`cell`, the feature kind and the sacred entity it hallowed) and values.
- A `covenant` with its promise, duty and the deity who made it.

A daughter's myth saves only what cannot be derived from its parent and its transformations, as the rulers record does. Deities are appended to `figures`, sacred places to `entities` and myth claims to `claims`, after everything library 4 writes, so no existing id moves. The vocabulary declares each motif, episode role, sacred-place kind and predicate, each with a gloss. It also declares whether a predicate is judged from the history, from the layers, or not at all, being belief. The reader prints a people's myths with their anchors, and the atlas can show sacred places. The atlas is not part of the first increment.

### Checking

`tests/check_lore.py` would check myths as it checks claims, separately from the builder:

1. **References.** Every myth, episode, deity, sacred place and cell resolves. Every daughter myth's parent is the myth of its people's `people_fled`, and each transformation is dated to the daughter's birth year.
2. **Anchors from the layers.** The validator loads `layers.npz`, verifies it against the lore header's digest, and recomputes every anchor's requirement at its cell. A peak must be the highest land within its radius, a sea anchor needs ocean within 2 km, and a cold motif needs the homeland's annual mean below its threshold. Every motif's requirements must hold on year-0 facts for a founding myth, or on facts of the birth year for a daughter's.
3. **Belief stays belief.** No claim whose predicate the vocabulary declares as belief, and no claim about an episode before year 0, is marked anything but `unsupported`. With supernatural none, no myth claim is marked `true` unless its predicate is declared as judged from the history or the layers.
4. **Judged claims.** `covenant_kept` is judged again from the census and events, `punished_for`'s premise from the census before the disaster's year, and `here_from_the_first` from the `peoples` table. A mark that disagrees is a failure, as now.
5. **Names.** Each deity name's old form is the name formed in its year's language. A daughter's inherited name is its parent's form in the split year evolved by the daughter's sound changes.
6. **Speakers.** A myth claim needs a living speaker, and a lost myth has no claims.

Flipping one claim of each new predicate must be caught, as for every earlier predicate.

## Random draws and determinism

- **No history draw.** Myths read the saved files. No history stream, stage seed or outcome is touched. `history.json.gz`, `layers.npz` and `rivers.json` stay byte-identical, and the generator stays `worldwright-regional/15`.
- **Own keys.** Every myth draw uses the lore's keyed generator, `seeded(seed, "myth", people, part, …)`, on keys no existing lore draw uses: a motif choice, a covenant, a transformation. Each is independent of the others and of every library 4 draw. Name slots take a generation, like every slot, so swapping a deity's name changes only `slots`, along with the cognate names in its daughters.
- **Order.** Myths are built after the whole of library 4, names included. Their figures, entities and claims are appended, so library 4's records keep their ids and bytes. The figure-name uniqueness set grows only after library 4's names are drawn.
- **Horizon.** A founding myth reads only year-0 facts and a daughter's only facts up to its birth year, apart from the covenant judgements and interpretations, which are told in 1500. Iteration is in sorted order so that `PYTHONHASHSEED` cannot change a result, the lesson of library 3's spelling score.
- **Redrawing.** A consumer may redraw one people's myths by a myth generation for that people, which also changes its daughters' inherited myths and the interpretations that cite them, and nothing else.
- **Cost, estimated:** about 90 myths a world, most of them compact daughter records, and 100–200 deity figures with slots. That is perhaps 20–35 KB compressed, or 15–30% of a lore file, and well under a second of building. The rulers record overran a similar estimate threefold, so the trial measures it (expectation 7).

## Minimum first increment

The smallest version that does what the creator asked:

1. A creation myth and an origin myth for each founding people, from a catalogue of about 30 motifs, ranked by homeland salience and anchored at year-0 cells.
2. Three to five deities per founding myth as named figures, and one to three sacred places per myth as holy entities, kept or forgotten.
3. Daughters inherit by re-anchoring, dropping and adding their flight, with cognate deity names.
4. One covenant per myth, judged in 1500 (`covenant_kept`), and one kind of interpretation: a disaster that broke it, told as punishment (`punished_for`). Also `here_from_the_first`.
5. The validator rules above and the reader's printout.

The first increment leaves out prophecy, borrowed and merged deities, myth change within a people, dedications of library 4's holy places, magical realism and high supernatural, myths fusing with aged claims, and prose.

## Questions for the creator

1. **Revise the decision?** *Recommended:* yes, in the words of [the decision under revision](#the-decision-under-revision). Myth has a primordial frame held at year 0 and aged accounts that drift into it. Neither changes geography or history, and the old reasoning stays recorded beside the revision.
2. **Where does myth live?** *Recommended:* in lore library 5, with a `myths` section, deities as figures and sacred places as entities. Nothing new goes in the history, and generator 15 stays.
3. **Where were the peoples before year 0?** *Recommended:* both kinds of origin. Autochthony fits anywhere. An arrival from beyond needs a coast or region edge within reach, and follows a real path to the founding site. Either way the origin is unsupported, since the record begins at year 0.
4. **How do daughters change their myths?** *Recommended:* by rule, from the refuge's land and the recorded flight (re-anchor, drop, promote, add the flight, invert), with a seeded choice where several rules fit. Changes are dated to the birth year, and there is no drift within a people until claims age.
5. **Do deity names age?** *Recommended:* yes, with the language, keeping the year-0 form as the old name, so that daughters have cognate gods. The alternative is a frozen sacred register, which could come later as liturgical words.
6. **Which events does myth read first?** *Recommended:* only disasters that break a covenant: great dyings, regional famines and the taking of the founding site. Prophecy fulfilled by conquest, and holy wells, are later increments.
7. **Do the founding peoples share an ancestral myth?** *Recommended:* not now. Five unrelated myths give the most contrast. Decide together with the open question of a common ancestor for the founding languages, since both would follow from one decision.
8. **Keep the myths of extinct peoples?** *Recommended:* yes. Record every people's myth, marked lost when no living people carries it, and keep its sacred places as forgotten holy places.
9. **Whose myth is true under high supernatural?** *Recommended:* defer. With supernatural none nothing before year 0 is true. A later design can decide whether high supernatural adds one true cosmogony, with each people's myth a version of it, as Dwarf Fortress's prototype myth generator tells one creation per world.

## Decided by the creator

The creator approved the nine questions with the recommended answers:

1. **The decision is revised** as in [the decision under revision](#the-decision-under-revision). Myth has a primordial frame held at year 0 and aged accounts that drift into it. Neither changes geography or history, and the old reasoning stays recorded beside the revision.
2. **Myth lives in lore library 5,** with a `myths` section, deities as figures and sacred places as entities. Nothing new goes in the history, and generator 15 stays.
3. **Both kinds of origin.** A people may be autochthonous or have arrived from beyond. Either way the origin is unsupported, since the record begins at year 0.
4. **Daughters change their myths by rule,** from the refuge's land and the recorded flight, with a seeded choice where several rules fit. Changes are dated to the birth year, and a people's myths do not drift until claims age.
5. **Deity names age with the language,** keeping the year-0 form as the old name, so daughters have cognate gods. A frozen sacred register may come later.
6. **Myth reads only covenant-breaking disasters** for now. Prophecy and holy wells are later increments.
7. **No shared ancestral myth** for the founding peoples now. It is to be decided together with a common ancestor for the founding languages.
8. **Extinct peoples' myths are kept,** marked lost when no living people carries them, with their sacred places kept as forgotten holy places.
9. **Whose myth is true under high supernatural is deferred.** With supernatural none, nothing before year 0 is true.

### After design 52

The creator read design 52 and approved three fixes, tried as design 52b, a follow-up rather than a frozen trial. Design 52's record and failures stand as they were.

1. **A beginning the refuge cannot support is a memory.** A daughter tells an inherited beginning whose requirement fails at its refuge, or whose feature the refuge lacks, as a memory of the homeland it was first told in. It is anchored there, at its old place, or at that homeland's first hearth if it had none. It is no longer told as a claim about the present land.
2. **Blame only where it is arguable.** `punished_for` is told only where the record supports its premise: the duty lapsed before the disaster. The gods' part stays unsupported, so every such claim is unsupported, and a covenant broken while the duty was kept is not blamed on the duty.
3. **The rarely drawn motifs get weights of their own.** *The world always was* weighs 2, as a third-ranked fact does, instead of 1. Journeys are drawn by salience, like every other motif, instead of evenly, so an arrival over the sea weighs as much as the sea's rank. Both rules were fixed before the rerun.

Design 52c corrects two of these within what was approved. Fix 3 means small weights: beginnings and journeys are drawn evenly, and *always was* and *over the sea* each weigh 0.5 against 1 for every other motif. For fix 2, the duty to keep the holy place reads only a holy place in the people's own homeland, never one remembered from an earlier homeland. Design 52's expectation that every world has a `punished_for` claim no longer holds.

### After design 52c

The creator answered the three questions design 52b and 52c left:

1. **Widen what counts as a lapsed duty.** Blame must still rest on the people's own history and be arguable, not invented. Design 52d does this.
2. ***Parted parents* leading 6 of the 15 founding myths is fine.** Even beginning draws stay.
3. **Names follow the fantasy "Common" convention,** in which the shared tongue is simply English. A separate proposal will cover it, so library 5's deity names are not changed here.

Design 52d widens a lapse to anything in the people's own record that the duty speaks to, before the disaster, checked in this order. The first that holds is recorded with the claim as its `lapse`:

- **Keep the first hearth:** the hearth was abandoned (`abandoned`, as before), or its households fell below half their peak since the myth's year (`dwindled`), or a place of the people was abandoned (`place_abandoned`).
- **Take no lord:** the hearth was in another polity (`hearth_ruled`, as before), or a place of the people within its 25 km homeland, or then anywhere, was in a polity whose capital was not of the people (`homeland_ruled`, `place_ruled`).
- **Keep the holy place:** no living place of the people lay within 10 km of its own creation place at any census since the myth's year (`holy_unkept`), not only the last one. A holy place remembered in an earlier homeland still gives nothing to keep.

The claim records its `lapse`, and `tests/check_lore.py` re-derives it. On the trial worlds, 2, 3 and 4 of 2, 8 and 5 broken covenants are blamed, as predicted before the run ([record](research/record.md#lore)).

## As built

Library 5 (`worldwright/lore/myth.py`) implements the minimum first increment on the creator's answers. Where the proposal left room, or where the build departs from it, it does as follows. Design 52's and design 52b's results are in the [record](research/record.md#lore).

- **Homeland facts.** A homeland is the land within 25 km of a people's first hearth: its founding site, or its refuge for a daughter. The facts are:
  - *sea*: ocean within the homeland;
  - *high*: land at least 800 m above the hearth;
  - *cold*: an annual mean below 6 °C at the hearth, or alpine ground;
  - *dry*: a moisture ratio below 0.5;
  - *wet*: a moisture ratio above 2.0;
  - *marsh*: at least 15% of the land;
  - *forest* and *grass*: at least half the land;
  - *lake*;
  - *river*: a reach draining 128 km² or more.

  Fishing needs water within 2 km of the hearth. Salience ranks the facts by how few of the five founding homelands share them, with ties broken in the order above, and motif weights are 8, 4 and 2 for the top three facts and 1 otherwise.
- **Catalogue.** 35 motifs in original wording: 8 beginnings, 11 shapings, 6 people, 5 journeys (the flight among them), the sign, 3 gifts and the covenant. Each declares the facts it requires, the feature it anchors, its deity's sphere, and whether it is set before year 0 or at the founding.
- **A founding people's myths.** The creation myth is a beginning, then the shaping episodes of the three most salient facts that have one, then further anchored shapings, ending with *the first hill*, until the myth holds three anchored episodes or none is left. The origin myth is the people episode, a journey, the sign at the first hearth, a gift and the covenant. The covenant's promise (no conqueror, no hunger or no sickness) and duty (keep the first hearth, take no lord, or keep the holy place) are drawn evenly and independently. Since design 52c, beginnings and journeys are drawn evenly among eligible motifs, with *the world always was* and *over the sea* weighing 0.5 against 1; people episodes keep salience weights. (Design 52b drew journeys by salience and weighed *always was* 2.)
- **Journeys are simpler than proposed.** An arrival from beyond anchors one feature of the homeland: the shore for *over the sea*, the highest land for *over the mountains*, and the largest river for *down the river*. It follows no least-cost path from the region's edge, and it needs no edge within reach.
- **Deities.** Each sphere in the myth gets one deity, in order of first appearance, up to five. A further sphere joins a deity that already holds a friend of it, or else joins the chief. The chief is the deity of the beginning, or else of the first episode that has one. No catalogue motif has a death or hunger sphere, so there are no preclusion rules yet.
- **Deity names.** A name joins a word of the deity's sphere with a title, a quality or the person affix, in the people's language at year 0. It ages with the language to 1500, and the slot keeps the year-0 spelling and sounds. Names are keyed by people, sphere and generation, and are unique among the world's founding deities. They are not checked against library 4's figure names, because those include rulers of later centuries, and checking them would break the horizon of expectation 2.
- **Holy places.** The kinds as built are:
  - `creation_place`: the anchor of the creation myth's beginning, or of its first anchored shaping;
  - `emergence_place`: the anchor of the people episode;
  - `landing` and `resting_stone`: the anchor of an arrival;
  - `sign_place`: the first hearth.

  These replace the proposed `creation_peak` and `first_water`, and the feature goes in a value. Holy places are not named yet.
- **Daughters.** Each anchored episode moves to the like feature within 25 km of the refuge (`re_anchor`). If the refuge has no like feature, a shaping episode is forgotten (`drop`) and any other episode keeps no place (`unmoor`). Since design 52b, a beginning the refuge cannot support, by its requirement or its feature, is remembered instead (`remember`). It keeps its place in the homeland it was first told in, or that homeland's first hearth, and its anchor names that people. A granddaughter keeps the same memory. The flight replaces the journey and the sign (`add_flight`). The deity of the refuge's most salient fact becomes chief (`promote`), and a deity left with no episode fades to a spirit (`demote`). The parent's chief is recast as the one who cast the people out (`invert`) when the raider was the parent's own people, which happened on none of the trial worlds. The covenant passes on unchanged and is now made by the new chief. Inherited deity names are the parent's year-0 sounds, evolved by the daughter's sound changes from its split onwards.
- **Told.** A myth is `living` if its people lives in 1500, `carried` if only a descendant people does, and `lost` otherwise. Only living peoples tell myth claims.
- **Claims.** Each claim and how it is judged:
  - `covenant_kept` is judged from the myth's year to 1500:
    - *no conqueror* fails at the first census that finds the hearth in another polity;
    - *no hunger* fails at the first population loss within 25 km of the hearth that is mostly deprivation;
    - *no sickness* fails at the first plague wave that takes lives at the hearth.
  - `punished_for` is told when the covenant broke. Its premise is that the duty lapsed at a census before the year of the breaking: the hearth abandoned, the hearth in another polity, or no living place of the people within 10 km of the creation place. Since design 52c, only a creation place in the people's own homeland counts; a remembered one gives no duty that can lapse. In design 52 the claim was false if the premise was false, and unsupported otherwise. Since design 52b it is told only where the premise holds, and it is always unsupported.
  - `here_from_the_first` is told by a people whose journey is *always here*, or whose people episode is an emergence anchored in its homeland. It is true for a founding people and false for a daughter.
- **Checking.** `tests/check_lore.py` loads `layers.npz` beside the lore file and verifies its digest. It then:
  - recomputes the homeland facts and every anchor;
  - re-forms every deity name and inherited cognate from the languages;
  - checks a remembered beginning against the homeland it names, which must be an ancestor's, and an unanchored beginning against its own homeland;
  - checks holy places' positions and kept status;
  - judges the three predicates again.

  A claim the vocabulary marks as belief must be unsupported. Lore built without layers has no myths.
- **Not built:** prophecy, borrowed or merged deities, dedications of library 4's holy places, named holy places, change within a people, paths of arrival, the atlas layer, and prose.

## Design 52, frozen

Frozen with this proposal, before any myth exists, and subject to the creator's answers. If approved, library 5 implements the minimum first increment in `worldwright/lore/`, on generator 15 histories of seeds 9022 (arid), 9001 (tropical) and 41 (cold), told in 1500 with supernatural none. The baseline is library 4 at 9e1e01e, whose saved files are recorded above. A threshold that rests on a measurement says so.

1. **Geography and history untouched.** On all three seeds `history.json.gz`, `layers.npz` and `rivers.json` are byte-identical to the baseline's. Library 5's lore, with the `myths` section, the appended deity figures, sacred entities, myth claims and their slots and vocabulary removed, is identical to library 4's apart from the library version.
2. **Myths read only their own time.** Each founding myth is identical, apart from covenant judgements and interpretations, when built from the history truncated to year 0: events, censuses and peoples after year 0 removed. Each daughter's myth is identical when built from the history truncated at its birth year.
3. **Every people has myths anchored in its land.** Each of the 33, 47 and 11 peoples has a creation myth and an origin myth, its own or inherited. Each founding myth has at least three episodes anchored within 25 km of its homeland or on its journey, and the validator confirms every anchor's requirement at its cell. No sea motif appears in a myth whose homeland and journey miss the sea, so none appears on 41, unless a journey reaches the coast.
4. **The land shows, and myths differ.** On each world, the five founding myths have at least three distinct beginning motifs, counting *the world always was*, and at least two of them carry a motif of the world's climate. The arid world needs drought or sun, the tropical world rain or forest, and the cold world snow, ice or winter. The measured homelands allow two, three and three. Across the 15 founding myths, no beginning motif occurs more than six times, and water motifs, which every homeland could take, lead no more than five myths.
5. **Inheritance is legible.** Every daughter myth keeps at least one of its parent's deities as a cognate whose name checks as in [checking](#checking), and differs from its parent's myth by at least one dated transformation. On each world, motifs shared between daughters of one parent (mean Jaccard) exceed those shared between peoples of different founding families by at least 0.2.
6. **Belief stays belief.** The validator finds no failure on any world: no claim about the time before year 0 marked other than unsupported, no judged claim at odds with the history or layers, and no claim without a living speaker. Flipping one claim of each new predicate is caught. Across the 15 founding peoples, `covenant_kept` is true for at least 2 and false for at least 5. With promises drawn evenly from the first three rows of the measured table, about 5 of 15 would be kept. At least one `punished_for` claim exists on every world.
7. **Cheap and repeatable.** The lore file grows by at most 30% compressed, and building lore takes at most 1 s longer per world, by the median of two interleaved runs. Building twice, and under four `PYTHONHASHSEED` values, gives identical bytes.
8. **Names are swappable.** Redrawing every deity name of one founding people changes only `slots`, its daughters' cognates included, and the validator passes on the result.

Reported as failure readouts even if every expectation holds:

- the share of myths led by water;
- cells held sacred by two or more peoples;
- daughters that kept no anchored episode;
- forgotten sacred places;
- covenants broken by the great plague, against those broken by anything else;
- interpretations whose premise is false;
- deity names that read badly, and motifs never drawn;
- daughter myths of single-hamlet peoples, which are most of them.

Then the creator reads, from each world, one founding people's myths with one daughter's, and one interpretation.

## From myth to religion: next steps

A plan approved by the creator after design 52. It is not part of design 52, whose expectations stay as frozen. Myth is what a people believes; religion is what it does with that belief. Steps 1 and 2 can never contradict the simulated world. Step 3 is where religion starts to shape it.

1. **Myth (design 52).** The gods, sacred places and promises the rest builds on.
2. **Religion as practice, in lore only.** This step adds:
   - rites and festivals, for a founding or a victory;
   - taboos, such as a feared plague that goes unnamed or a sacred grove that goes uncut;
   - keepers of sacred places;
   - worship centres at holy places that survive. These give the [project brief](project-brief.md)'s "declining religious center" site identity something to rest on.

   All of it follows from myths and recorded events, as library 4 does, and it changes no outcome.
3. **Religion that changes the history.** This needs a new generator and its own trial:
   - pilgrimage as a livelihood, listed among the candidates in [more livelihoods](livelihoods.md#candidates) as a link point to this work;
   - religious disputes that change who controls land or trade ([backlog](backlog.md#settlement-history), alliances and disputes);
   - conversion and splits when a people moves or is conquered.

## The First Hearth

An English retelling of the Fezoun origin myth at Mendeim, accompanied by a Fezoun translation in the language of year 1500. Moulming's call, the guiding bird, Peinkum's gift of seed and the promise to Feltei come from the saved world. The girl and the man who offers to guard the fire are characters written for this telling.

### English edition

When Moulming called the first Fezoun out of the lake, they came ashore shivering. The children needed a fire. Everywhere their parents tried to build one, water seeped up around their feet. A girl searching for dry wood saw a bird land on a flat rock with a twig in its beak.

The bird dropped the twig. The girl picked it up. Its underside was dry. She called her father over, and together they gathered enough wood to light a fire on the rock. That was how the bird showed the Fezoun where to build their first hearth.

Peinkum gave the people seed. By harvest time they had grain to grind, and the girl baked a little loaf in the ashes of that same fire. She had made it for her brother. As she brushed off the ash, a man held out his hand.

“Give me the first loaf from every baking,” he said. “I'll guard the fire through the winter. You can sleep, and I'll decide who has a share.” Some were ready to agree. They knew what it cost to sit up all night feeding a fire. But the girl broke the loaf in two. She gave half to her brother and held the other half out to the man. “You can eat with us,” she said. “My brother can get his share from me.”

That night her father tended the fire. The next night another family did it. At the hearth the Fezoun promised Feltei that they would take no lord. Feltei promised them something in return. As long as they kept that oath, the great sickness would pass their hearth by.

Years later, when the girl was an old woman, she told a child about that first winter. “I know how it ends,” the child said. “The man who guarded the fire became your lord.” The old woman took a loaf out of the ashes and gave the child the first piece. “We did not take a lord.”

### Fezoun translation · Soujem peinmis

Uni Moulming mimnulne soujem Fezoun bemli ku, su leimloune kouvel fouvou mounoum. Chemefeim fudhene klouble. Edhes tum su pudhufeim penene beiyu pul chim, ming ekline chilei pene tum su chilkoufeim. Emoul pivu mounoum chimne nile tun sheisne dil buvei liyou pleijei eji moudhil nimkou ivil tum cheil muzu.

Dil luyusne nimkou. Emoul cheingchemne cheil chilei. Tum cheil bine nilene. Cheil mimnulne tum cheil dung sheisneim sun blemel su nezisne nemfil tun beiyu sheingdi klouble liyou eji. Evim ine dil limfene Fezoun mouzeis beiyu pul tum su soujem peinmisne.

Peinkum sulne koudhe mou chenshe. Pleves ijem uze su fiflene fenim beiyu ivim sun emoul chekloune dei louschel ivil cheleingfeim moumel evim ouvei klouble. Cheil peji pulne cheil chimne tum cheil fimi. Tuvu cheil temoune ejes cheleing, moum meingne fleiflu tum cheil leze.

“Sutle sul soujem louschel mou ble iyou shiklu belchil,” cheil noujemne. “Ble slou mumli klouble mizel kou. Fi kleslou leilpe sun ble slou nudhoun sunfu fifle elei.” Tizil telbum beiyu chelune. Su fivene shijem cheil ouje beiyu beimpun chilei bumsu dukli eve mounoum klouble. Eivem emoul izelne louschel ivil soulis. Cheil sulne cheinbou mou tum cheil fimi sun meingne loume cheinbou fleiflu mou moum. “Fi kleslou lume moudhil flu,” cheil noujemne. “Tum ble fimi kleslou fleiple tum cheil elei iyou ble.”

Evim dukli tum cheil dung bluzune klouble. Livi dukli uyul didhis shembine cheil. Peinmisabeng Fezoun souzeine Feltei evim su oujel umin tevil ithumul. Feltei souzeine su ume klivein. Cheze su duloune evim dinchem, dul dounbu oujel bimle tum su peinmis pleves.

Pinfeim suyung uni emoul moul ijimne, cheil noujemne cheme ilim evim soujem kou. “Ble five ine cheil nule,” cheme noujemne. “Moum sunfu mumline klouble cheimulne tum fi ithumul.” Moul ijim umine louschel bemli cheleingfeim sun sulne soujem udhim mou cheme. “Flu peim umine ithumul.”

### Reproducing the book

With generator 19 seed 41, default founders and quarrying, render the saved region using `python -m worldwright render REGION --no-open` and open **Read The First Hearth**. The atlas opens the English edition and offers the Fezoun translation beside it. Each passage binds proper names from `myth:k0:creation` and `myth:k0:origin`. The trial ran on Windows with Python 3.12.10 from baseline `7c89609` plus the book changes.

Both editions now take the authored English title and six passages as their only source. This page reproduces the atlas output. An earlier trial required a second English script and lost the distinction between giving someone half a loaf and giving them bread. The current translator reads the two halves, their recipients and the offer of a share directly from the sentence. A review gloss for the covenant begins with `as_long_as` and retains both the oath and the conditional promise. The first draft's wet-footprint opening also proved hard to follow in English. The revised tale follows the girl from the lakeshore to the fire.

On this seed the book vocabulary report lists 49 meanings or grammatical markers present in the dated language and 98 supplied by the literary vocabulary. It also identifies Feltei, Fezoun, Moulming and Peinkum as names. All six passages parsed. This measures coverage. Review of further books is needed to judge ambiguous readings and style. [Translation and vocabulary inventory](languages.md#english-books)
