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
| Grammatical Framework ([tutorial](https://www.cse.chalmers.se/research/group/Language-technology/darcs/GF-langtech.old/doc/gf-tutorial.html); Ranta, [JFP 2004](https://www.cambridge.org/core/journals/journal-of-functional-programming/article/grammatical-framework/09C4B3F43447ADDB0F632C64F195BC9C)) | Translation through a language-independent abstract syntax: each language has a concrete syntax that writes meanings out, so one parse serves every language. | Read English once into clauses of meanings and roles, and let each generated grammar write them. | A fuller abstract syntax if curated text needs more than simple clauses. |
| Vulgar's translator ([page](https://www.vulgarlang.com/translator/)) | A commercial conlang generator whose translator applies a generated language's word order and affixes to simple English sentences, with a gloss mode for the rest. | Confirms that simple sentences plus a gloss are a useful target. Nothing copied. | None for now. |
| Greenberg's word-order universals ([list](https://en.wikipedia.org/wiki/Greenberg%27s_linguistic_universals); Dryer, [correlations](https://www.acsu.buffalo.edu/%7Edryer/DryerGreenbergian.pdf)) | Verb–object order predicts adposition order: verb-initial languages use prepositions, verb-final ones mostly postpositions. | A case written as a separate word comes after its noun in a verb-final language and before it otherwise. | None for now. |
| Dwarf Fortress word symbols ([wiki](https://dwarffortresswiki.org/index.php/Language_words.txt)) | Words tagged by sphere, such as death or water, and names built from the spheres that fit. | Names drawn from meaningful words; here the fit comes from events. | None for now. |

## Model

1. **Parts.** A sound system (inventory, syllable shapes, spelling), a vocabulary (meanings with words, and meaningless roots for names), and a grammar. The grammar covers word order, compound order (modifier first or head first), and affixes for plural, possessive, agent, place, diminutive and a people's name. Each part has its own seed. Affix forms are coined from the sound system with the grammar's seed, so swapping the vocabulary leaves the grammar unchanged, and swapping the grammar leaves the vocabulary unchanged.
2. **Time.** A language is born in a year: year 0 for a founding people, the year a refuge people arose for a daughter. A daughter starts from its parent as it was that year. Every language then takes a dated regular sound change every two or three centuries, replaces each core word with about 2% chance a century, and applies each change to every word it then has.
3. **History.** A people's first raid, war, submission, famine, plague, mine, market and town each give it a word, dated to the event and referring to it. The people borrows the word from the other party (the raiders, the attacker, the overlord, a trading partner) at a rate set by the word's field, adapting its sounds. Otherwise it coins a compound from its own words: *hunger-year*, *night-fire*, *grey-guest*.
4. **Names.** A place is named in the year it was founded, from its founding people's language as it was then, by the grammar's compound order and only from words true of the place. The name then takes every later sound change of that language until another people holds the place or it is abandoned, when it becomes a fossil. Old names are worn and opaque, new ones transparent. A people's name is formed when the people arises. Personal names combine meaningful words.
5. **Myth (later).** Once claims age, a people may stop naming a plague or a feared raider and use a circumlocution, turn a hero's name into a word, or keep sacred words. All of these are dated and refer to the claim.
6. **Output.** Each people's language in the lore file: its parent and year of birth, its dated sound changes, a grammar sketch, the words that gloss place names, and for living peoples a dictionary with each word's origin (inherited, replaced, coined or borrowed), year, and the event or people it came from. Each name records when it was formed and as what.

## Quality

A language has eight measures from 0 to 1 over its words for the core and place meanings, and a score of 1 less the sum of each measure's shortfall from 1. A score of 1 means no defect was found, and each defect costs its size:

- **distinct:** one minus the share of meanings sharing a word with another meaning.
- **clear:** one minus the share of words that differ from another word by one sound. It counts against the score only below 0.25: short common words a sound apart are normal in languages, and a reading of generated languages found they did not matter.
- **short:** 1 while core words average 5 written letters or fewer, and falling beyond.
- **varied:** one minus the share of words that repeat a syllable, such as *rauraur*.
- **roomy:** the share of distinct words among 400 two-syllable coinages, a measure of how many names the sounds allow.
- **endings:** the effective number of distinct word endings (the last three sounds, by entropy) over 90. Languages whose words mostly end alike, such as in *-le* or *-iru*, had 60–70; others had 90–130.
- **beginnings:** the effective number of distinct first two sounds over 50. Languages whose words mostly start alike had 35–45.
- **spelling:** the share of words a reader reads back as spoken, taking the longest letter group that spells a sound. It falls when *s* then *h* could be read as *sh*.

Readability also shapes generation, after a reading of twelve generated languages found that spelling and repeated endings decided most of how a language felt and the first five measures missed both:

- Spellings are only those an English reader reads as meant: *sh*, *ch*, *th*, *dh*, *ng*, *j*, and *ei*, *ai*, *ey*, *ou* or *au* for diphthongs, never *x* or *sj* for *sh* or *c* for *k*.
- A word may begin with a consonant pair only from a set an English reader can say (*pl*, *br*, *tr*, *sl*, *shr* and the like, not *tl*, *zl* or *sr*). It may end in one only after a nasal, liquid or *s*, never a nasal before a nasal or liquid, and a nasal before a stop only where they match (*-mp*, *-nt*, *-nk*).
- Neighbouring obstruents agree in voicing, as in most languages: *kd* becomes *gd*.
- Epenthesis opens a cluster that starts with a stop or fricative other than *s*, using a copy of the vowel before it, so the new vowels echo the word instead of all being *e*.
- A word replaced over time, and a grammatical form, never takes a form the language already has for another meaning.
- Town fits every place, so a name of a root and *town* mostly gives way to a name of roots. That keeps names from telling nothing, and keeps head-first languages from starting every name alike.
- After every sound change, a word that broke these rules is mended: *h* dropped before a consonant, the middle of three consonants dropped, a bad final consonant dropped, a bad initial pair opened by the word's first vowel.
- A language never takes the same sound change twice, nor starts with its parent's last. It skips a change that would make more than 2% of its words sound alike, as contrasts that distinguish many words resist merging ([Wedel, Kaplan and Jackson 2013](https://experts.arizona.edu/en/publications/high-functional-load-inhibits-phonological-contrast-loss-a-corpus/)). It also skips one that would push its endings below 90, its beginnings below 50, or its diphthongs above 12% of its sounds.
- A figure's name has at most four syllables.

Generation draws four sound systems for each founding people and keeps the one whose first vocabulary scores best. Against my own ratings of twelve languages, read aloud before the score was set, the score's rank agreement was 0.55. It finds defects well. Among languages without defects, it cannot tell which feel best. At the world level, unrelated languages should share few words, and related ones should share more the more recently they split.

## First increment

Parts drawn separately; dated sound changes and replacements; words for the history's events, coined or borrowed; names formed at founding that age or fossilize; the quality score with best-of-four sound systems; and the language section of the lore file. Myth-driven change, glossed inscriptions and grammar change in daughters wait.

As built:

- 118 core meanings in eleven fields (body, kin, sky, earth, life, home, quality, number, time, spirit, action), the 24 place words, and nine event words: raid, refuge, war, lord, famine, plague, mine, market and city. The core list is authored after the Swadesh lists; no list is copied.
- Daughters keep their parent's grammar and sounds; only the words change. The first sound change of a daughter comes 30–120 years after it splits off.
- An event word is borrowed only from another people. A compound longer than three syllables keeps only the first syllable of its modifier, as compounds shorten.
- A figure's name is formed in the language as the lore is told, from a quality or a thing before a thing, such as *wolf-heart*, or a thing with the person affix, since figures carry no year.
- Names that repeat a run of sounds, such as *rauraur*, are rejected.

## Translation

Curated English needs to reach a generated language, so `worldwright/lore/translate.py` is a rough translator. It reads English into clauses of meanings and roles, as Grammatical Framework uses an abstract syntax, and each language's grammar writes them out:

- **Grammar.** Each grammar adds past and future markers on verbs and cases for "to" and "at" on nouns. These are drawn after the other affixes, so no earlier draw or name changes. A tense may be a suffix, a prefix or a particle. A case may be a suffix, a prefix or an adposition, after its noun in a verb-final language and before it otherwise. Present tense is unmarked, the copula is left out, and a past or future predicate takes the tense marker.
- **Words.** Five pronouns (I, you, he for he, she and it, we, they) and the particles *and* and *not* are coined after every other word and never replaced.
- **What it reads.** Plain declarative sentences: a subject, a verb with will, did, not or a past form, an object, and phrases with to, toward, into, for, at, in, on, by or near. Clauses join with *and*, and a second clause with no subject of its own leaves the shared subject out. *Of* and *'s* mark possession, and *the people of X* takes the people affix. English plurals, agent nouns such as *raider* and irregular pasts are recognised, along with a few synonyms such as *king* for lord.
- **What it does not.** Questions, commands, relative clauses, passives and any word the language lacks. A missing word is written in brackets and reported, and a capitalised name passes through unchanged, taking a case affix after a hyphen.

`python -m worldwright.lore.translate REGION PEOPLE "text"` prints each sentence and a gloss, such as *Waraneinruthureih thauzith Xeiwir-feith zas rurhuszith rauthihureih* for "The raiders came to Xeiwir and took the cattle" in the Firzuhu tongue of seed 9001 (AGT-raid-PL come-PST Xeiwir-TO and take-PST cattle-PL). The translator reads the saved history to rebuild the language; the lore file's grammar sketch and dictionary carry the same markers and words for a tool without Worldwright's code.
