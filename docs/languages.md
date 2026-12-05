# Languages from history · design notes

Library 3 gives each people a naming language and each refuge people a daughter of the language it fled (see [Lore](research/record.md#lore) in the record). This note proposes a fuller model: small, usable languages whose sounds, words and names come out of a world's history. It was a proposal for review; the first increment, described at the end, is library 3's provider tongues-v2 in `worldwright/lore/language.py` and `names.py`.

## Aims

- **Small but usable.** About 150 meanings with words, a one-page grammar, and rules for building names, epithets and short inscriptions. Enough for a downstream tool to name and label things consistently, not a full conlang.
- **Downstream from history and myth.** A language is a record of what happened to its people. Its splits follow the recorded peoples. Contact leaves borrowed words. Events coin words, and names keep the form of their time. Later, aged claims and myths change words through taboo, eponyms and sacred vocabulary. Nothing in a language feeds back into the history.
- **Separate parts.** Sounds and spelling, vocabulary and grammar are drawn from independent seeds. They combine freely, so a world has more distinct languages, and one part can be swapped without changing the others.
- **Measured.** A quality score says how usable a language is, and generation rejects poor draws.

## Prior work

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Tolkien's languages (*The Etymologies*, Appendix F of *The Lord of the Rings*) | Languages and a mythology developed together. The Elves' migrations split their languages, a ban turns Quenya into a language of lore, contact brings loanwords, and names come in layers. | A language tree that follows migrations, events that change a language's standing, and layered names. | Which of these a generated history supports. |
| Swadesh lists; Lees, *The basis of glottochronology* (1953, [paper](https://isidore.co/misc/Physics%20papers%20and%20books/Zotero/storage/CQSZ6LBH/Lees%20-%201953%20-%20The%20Basis%20of%20Glottochronology.pdf)) | A list of basic meanings, and a measured rate at which they are replaced: about 80% kept per millennium, though the rate varies. | Authored core meanings, and replacement at about 2% per century. | Whether that rate keeps related languages recognisable over 1,500 years. |
| World Loanword Database ([WOLD](https://wold.clld.org/)); Tadmor and Haspelmath's Leipzig-Jakarta list | How often each semantic field borrows: warfare, religion, housing and clothing often; kinship, the body and perception rarely. | Borrowing rates by field. No data copied. | Whether borrowings show a reader who traded with or ruled whom. |
| Kirby, Cornish and Smith, iterated learning ([PNAS 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2504810)) | Languages grow regular and compositional as each generation relearns them. | A reason to build names and words compositionally, from reused parts. | None for now. |
| Zompist's *Language Construction Kit* and [SCA²](https://www.zompist.com/sca2.html); O'Leary's naming languages ([code](https://github.com/mewo2/naming-language), MIT) | Phonology, morphology and lexicon for a conlang; regular sound change; naming languages from sounds and syllable shapes. | Sound systems, ordered sound changes, morphemes reused in names. | Already in use in library 3. |
| Dwarf Fortress word symbols ([wiki](https://dwarffortresswiki.org/index.php/Language_words.txt)) | Words tagged by sphere, such as death or water, and names built from the spheres that fit. | Names drawn from meaningful words; here the fit comes from events. | None for now. |

## Model

1. **Parts.** A sound system (inventory, syllable shapes, spelling), a vocabulary (meanings with words, and meaningless roots for names), and a grammar. The grammar covers word order, compound order (modifier first or head first), and affixes for plural, possessive, agent, place, diminutive and a people's name. Each part has its own seed. Affix forms are coined from the sound system with the grammar's seed, so swapping the vocabulary leaves the grammar unchanged, and swapping the grammar leaves the vocabulary unchanged.
2. **Time.** A language is born in a year: year 0 for a founding people, the year a refuge people arose for a daughter. A daughter starts from its parent as it was that year. Every language then takes a dated regular sound change every two or three centuries, replaces each core word with about 2% chance a century, and applies each change to every word it then has.
3. **History.** A people's first raid, war, submission, famine, plague, mine, market and town each give it a word, dated to the event and referring to it. The people borrows the word from the other party (the raiders, the attacker, the overlord, a trading partner) at a rate set by the word's field, adapting its sounds. Otherwise it coins a compound from its own words: *hunger-year*, *night-fire*, *grey-guest*.
4. **Names.** A place is named in the year it was founded, from its founding people's language as it was then, by the grammar's compound order and only from words true of the place. The name then takes every later sound change of that language until another people holds the place or it is abandoned, when it becomes a fossil. Old names are worn and opaque, new ones transparent. A people's name is formed when the people arises. Personal names combine meaningful words.
5. **Myth (later).** Once claims age, a people may stop naming a plague or a feared raider and use a circumlocution, turn a hero's name into a word, or keep sacred words. All of these are dated and refer to the claim.
6. **Output.** Each people's language in the lore file: its parent and year of birth, its dated sound changes, a grammar sketch, the words that gloss place names, and for living peoples a dictionary with each word's origin (inherited, replaced, coined or borrowed), year, and the event or people it came from. Each name records when it was formed and as what.

## Quality

A language is scored from 0 to 1 by the geometric mean of five measures over its words for the core and place meanings:

- **distinct:** one minus the share of meanings sharing a word with another meaning.
- **clear:** one minus the share of words that differ from another word by one sound.
- **short:** 1 while core words average 5 sounds or fewer, and falling beyond.
- **varied:** one minus the share of words that repeat a syllable, such as *rauraur*.
- **roomy:** the share of distinct words among 400 two-syllable coinages, a measure of how many names the sounds allow.

Generation draws four sound systems for each founding people and keeps the one whose first vocabulary scores best. At the world level, unrelated languages should share few words, and related ones should share more the more recently they split.

## First increment

Parts drawn separately; dated sound changes and replacements; words for the history's events, coined or borrowed; names formed at founding that age or fossilize; the quality score with best-of-four sound systems; and the language section of the lore file. Myth-driven change, glossed inscriptions and grammar change in daughters wait.

As built:

- 118 core meanings in eleven fields (body, kin, sky, earth, life, home, quality, number, time, spirit, action), the 24 place words, and nine event words: raid, refuge, war, lord, famine, plague, mine, market and city. The core list is authored after the Swadesh lists; no list is copied.
- Daughters keep their parent's grammar and sounds; only the words change. The first sound change of a daughter comes 30–120 years after it splits off.
- An event word is borrowed only from another people. A compound longer than three syllables keeps only the first syllable of its modifier, as compounds shorten.
- A figure's name is formed in the language as the lore is told, from a quality or a thing before a thing, such as *wolf-heart*, or a thing with the person affix, since figures carry no year.
- Names that repeat a run of sounds, such as *rauraur*, are rejected.
