# Political and sacred memory · design proposal

Annals and oral traditions most often keep rulers, conquests, rebellions that threw off a lord, and holy places. Worldwright's lore tells none of these yet, because the history does not record them in a usable form. This note surveys prior work, measures what one saved history already holds, and proposes a small addition to the history, the lore it would enable and a first trial. Nothing here is implemented or decided. It extends the model in the [modular lore notes](modular-lore.md) and awaits the creator's review.

## Prior work

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Dwarf Fortress legends ([XML dump](https://dwarffortresswiki.org/index.php/XML_dump), [position mechanics](https://dwarffortresswiki.org/index.php/Advanced_Entity_Position_Mechanics)) | Historical figures hold positions in entities, such as queen or general, recorded as links with the events that make or end them. DFHack's `legends_plus.xml` adds what the vanilla export leaves out. | A reign as a link between a ruler and a polity, with start, end and the events that bound it, kept apart from the event list. | Whether reigns without individual lives are enough for a reader. |
| Crusader Kings III, dynasties and houses ([dev diary 1](https://forum.paradoxplaza.com/forum/threads/ck3-dev-diary-1-dynasties-houses.1270519/)) | A dynasty holds houses. A distant member can found a cadet house, and house leadership follows succession. Claims on titles are pressed by war. | Houses by simple rules: an heir continues a house, a breakaway founds a new one. A pretender's claim fits the claims layer. | Whether rule-made houses read as lineages. |
| Ultima Ratio Regum ([game page](https://www.markrjohnsongames.com/games/ultima-ratio-regum/), [altars](https://www.moddb.com/news/procedural-altar-generation)) | Generated religions, each with its own buildings, altars and relics. | A holy place's form can vary by people. This search found nothing on how it generates dynasties. | None until belief has a layer. |
| Felt and Winnow ([Felt](https://mkremins.github.io/publications/Felt_SimpleStorySifter), [Winnow](https://github.com/mkremins/winnow)) | Declarative patterns over an event log; Winnow sifts while events arrive. | Worldwright sifts after the fact, so Felt-style joins suffice: a conquest and a later rebellion by the same place against the same polity. | None beyond the patterns below. |
| Anglo-Saxon Chronicle ([overview](https://en.wikipedia.org/wiki/Anglo-Saxon_Chronicle), [blank years](https://thijsporck.com/2020/09/15/when-medieval-chroniclers-have-nothing-to-report-the-years-190-381-in-the-anglo-saxon-chronicle/)) | Year-headed entries open with "Her" ("in this year") and tersely note accessions, deaths and battles. Empty years stay blank or are dropped. | An annal is a list of years with references to reigns and events, which a consumer can render. | Whether one polity's annal reads well; rendering waits. |
| Henige on oral chronology ([1971 article](https://www.cambridge.org/core/journals/journal-of-african-history/article/abs/oral-tradition-and-chronology/A5492CFB8683BF2F43D99AA55F81C825)), Miller on Kasanje ([article](https://www.cambridge.org/core/journals/history-in-africa/article/kings-lists-and-history-in-kasanje/A1E0485E67F987CC2CD47BF3479404C9)) | Orally kept king lists more often lengthen the past than telescope it. They drop dynastic changes and second reigns and show suspiciously regular succession; remote periods are telescoped. Known from abstracts and citations. | Aging rules for king lists: a claimed start too early, one unbroken line where houses changed, forgotten middles. | Distortion that stays traceable, once claims age. |
| Cunnison on perpetual kinship (1955, [as cited](https://www.cambridge.org/core/journals/journal-of-african-history/article/disembodying-sovereignty-divine-kingship-in-central-african-historiography/D1845F8ED1F6930A2840F9B376E3219C)), Gray on positional succession | A successor takes a predecessor's name and place in a kin network, so a title outlives its holders. Only secondary accounts were read. | A naming option: a house's rulers share one title name. | Whether it reads as distinct from a name per ruler. |
| Vansina, Bohannan and Barnes (in the [modular lore notes](modular-lore.md#prior-work)) | Living memory reaches about 80 years; genealogies back present claims and forget links that no longer matter. | Name rulers within living memory and the founder; drop the middle. | As above. |
| Founders' cults ([oikistes](https://en.wikipedia.org/wiki/Oikistes)), [Battle Abbey](https://www.english-heritage.org.uk/visit/places/1066-battle-of-hastings-abbey-and-battlefield/history-and-stories/the-foundation-of-battle-abbey), [royal sites of Ireland](https://en.wikipedia.org/wiki/Royal_sites_of_Ireland), [holy wells](https://en.wikipedia.org/wiki/Holy_well) | Greek colonies kept a hero cult at the founder's grave, often in the agora. William built Battle Abbey as a penance on the battlefield, its altar where Harold fell. Irish kings were inaugurated at ancestral ceremonial sites such as Tara, whose stone is said to be the Lia Fáil, rather than at a residence. Wells became holy in large numbers. Plague vows and hunger stones are already in the [record](research/record.md#lore). | Holy places attach to a founder, a seat, a battle, a plague or water. Each can be a located entity bound to a situation. | Which triggers are rare enough to matter. |

## What the history keeps now

*Observed* on tropical seed 9001 at b0f15f2 (generator 14), generated with default settings by `python -m worldwright generate --seed 9001 --output runs/political-memory/9001 --no-open`. The throwaway scripts are in the untracked `experiments/political-memory/`. `history.json.gz` is 11.4 MB with 49,918 events.

- Each decade's census gives every living place's polity, named by its capital's place id, and its role: capital, seat, vassal or place. It also lists polities of two or more places with kind and size. In 1500 there were 93 such polities: 34 kingdoms, 12 empires, 20 city-states and 27 chiefdoms; the largest held 85, 62 and 48 places. Over the history 558 places led a polity of two or more, and 277 led a kingdom or empire.
- The ledger holds 4,147 wars (2,358 annexed the target whole and 1,710 were repelled), 2,164 submissions and 8 territorial submissions, 2,187 rebellions (667 succeeded) and 2,898 succession crises (1,664 with breakaways).
- No ruler is recorded. Each decade a polity with subordinates draws a ruler's death on the `polity` stream; a death in a kingdom or empire without a crisis leaves no trace. Every one of the 2,898 crises falls on a drawn death. Replaying the draw against the previous census found about 4,070 ruler deaths, 1,153 of them silent, and 5,511 reigns: median 10 years at the decade's resolution, 14% of 40 years or more, the longest 140.
- Polities are young. 55 of the 93 living in 1500 took their present form after 1420, 33 between 1000 and 1420 and 5 earlier, the oldest in 670. 35 began with a successful rebellion and 9 with a breakaway at a ruler's death.
- 508 successful rebellions threw off the polity that had conquered the rebel (459) or received its submission (49), after a median 40 years. 107 left a polity of five or more places, 94 rebels still lead one in 1500, and 50 rose after 1420.
- 191 wars annexed a polity of five or more places, 102 of them ten or more, and 95 of the 191 conquerors still rule in 1500. Every one of the 102 conquered capitals still lives: no royal seat was ever abandoned. Of 153 places that once headed a kingdom or empire of ten or more places, 102 head nothing in 1500. Only 10 of the 93 living capitals were never annexed and never submitted.
- War events name the target polity and the places that lost people, a median of two, but not where each battle was fought. Battles are small: a median 12 households died in those conquests, and the deadliest war killed 136.
- *A representative oddity:* power counts only households, so in 1220 a lone city of 737 households (place 152800) annexed the 50-place empire of place 149228, whose capital had 356, in the decade that empire lost a rebellion (e34428) and put down another (e34427). It is an empire of 62 places in 1500. This follows the rules; lore must tell it as the history has it.
- The history has no religion, shrine or sacred site. Lore already places founders' cairns, plague pits, vows and famine graves. Candidates in the record: the five first founders, all alive in 1500, the 29 refuges that dug their own well, and long-held seats.

## Proposal

### What the history should record

Record, never decide: nothing proposed here changes an outcome.

1. **Reigns.** A new top-level `rulers` section with one record per reign of a polity that has subordinates: id (`r1`…), polity, house, start and end decade, how it began (`founded`, `heir`, `contested`, `breakaway` or `rebellion`), how it ended (`died`, `conquered`, `submitted`, `fell` when the capital is lost, or open in 1500), the predecessor, and the event that ended it, if any. Its source is the death draw that `successions()` already makes. A place gains a reign when it first heads a polity with subordinates. A capital that loses every subordinate keeps its ruler, who cannot die by the draw until it regains one.
2. **Houses, by rule.** An heir continues the house. At a succession crisis the house keeps the capital, and each breakaway capital starts a house. A successful rebel starts a house unless it was a vassal seat, which keeps the house it had before it was taken: a restored line. A conquered or submitted house stops reigning but lasts while its capital is a vassal seat.
3. **Battles.** A `battles` detail on each war event lists the places fought at in order and who held each.

These stay out of the ledger because event ids are positional (`e2185`): new events would renumber every later event that lore cites, and the history's own rules scan the ledger. With a separate section, the saved history, minus the new section and the war detail, stays byte-identical to generator 14.

*Cost, estimated:* 5,511 bare reign records on 9001 were 355 KB of JSON and 33 KB compressed, 0.3% of the history file. Houses and links should keep the section under 100 KB compressed. Replaying all 10,322 draws outside the history took 0.14 s. In place the record adds bookkeeping only, well under 1% of a minute's generation.

*Random draws:* items 1–3 need none, and change no existing outcome. Anything that makes a ruler a person would need new draws: an exact death year within the decade, age, sex, kinship to the predecessor or cause of death. That belongs on a new `ruler` stream, which gets its own `--stage-seed ruler=N`, read only by the record, so redrawing it moves no place, death or border. Defer it; lore slots and claims can carry such detail. Rulers who sway war odds, succession rules that change crisis odds, regencies, moving capitals and temples that draw traffic would all change outcomes. Each would be a history trial of its own and is not proposed.

**Holy places** stay in lore as located entities, which need nothing new from the history except battles:

| Origin | Trigger in a saved history | Entity |
| --- | --- | --- |
| Founder's grave | the seat of a house still reigning in 1500, or a first founder | founder's tomb |
| Royal burial ground | the seat of a house of five or more reigns | barrows |
| Inauguration site | the seat of the oldest living house, or where a restored line resumed | inauguration stone |
| Battlefield | the deciding battle of a kept conquest | the victor's chapel or the fallen's cairn |
| Plague vow | a great dying, as now | vow |
| Holy well | a refuge that dug its own well and lives in 1500 | holy well |
| Spring, hill or rock | needs named geography ([place-lore](backlog.md#lore-and-exploration)) | later |

With no supernatural, a holy place's power is a claim, and some can be judged: "our well never failed" is false if the place ever lost people to drought.

### What lore it enables

- **Situations:** a *house* of five or more reigns, the stuff of a king list; a *conquest* of a polity of ten or more places (102 on 9001); a *liberation* from the polity that took the rebel (107 left five or more places); a *fallen seat* that once headed a kingdom (102); and a *broken realm*, a kingdom's crisis with three or more breakaways. Each is capped at 12 by salience, as now.
- **Modules,** in competing groups of three or more: king list, royal barrows or inauguration stone; victory chapel, cairn of the fallen or tribute stone; liberation day, oath of the free or a broken yoke kept as a relic.
- **Claims,** each judged from the record: `unbroken_line`, false where the house changed; `restored_line`, true only where a vassal kept its house; `never_conquered`, true for 10 of 93 living polities on 9001; `land_was_ours`, true when the conquered capital had once belonged to the conqueror's polity; `fell_while_divided`, true when the victim lost a rebellion or suffered a crisis that decade; `ruled_since`, a year that aging may push earlier.
- **Figures:** rulers are the first figures the history records rather than modules inventing them, cited as `ruler:r123`. Each has a name slot and an epithet drawn from its reign and ranked by rarity on its world, as famine names are: the Conqueror, the Liberator, the Restorer, the Long, the Last. Positional succession is an option for the name provider.

Three examples from seed 9001, as a tradition might tell them, with what the record supports in brackets:

> *The kingdom of 147144 held 151248 as a vassal and took it back by war in 1440 [e46895]. In 1470 151248 rose and threw it off [e48311], and before the decade was out it took the 43-place kingdom of 172210 whole [e48351].* In 1500 151248 rules 48 places. Its ruler of 1470 is the Liberator or the Conqueror, whichever is rarer on this world. Its people's `restored_line` is true, since the vassal seat kept its house, and a victory chapel stands where 172210 fell.

> *The kings at 125363 have ruled since the first founding.* The place was founded in 640 and has headed a polity since 860, growing from a two-place chiefdom into a kingdom of 12 places. The record gives 28 rulers, 17 succession crises and 29 submissions received. The claim `ruled_since` 640 is false by 220 years, as Henige would expect. The king list names the rulers since 1420, keeps the founder and the troubles of the 1180s–1200s, crises in three successive decades, and forgets the rest. Royal barrows stand at 125363.

> *The empire fell to a single city while its lords fought their own rebels.* This is the 1220 conquest above. The `fell_while_divided` claim of 149228, a vassal of the empire of 152303 in 1500, is true. The `land_was_ours` claim of 152800, now an empire of 62 places, is also true: 149228 was one of its places in the census of 370–410, eight centuries earlier.

## What to test first

Proposed design 50, a frozen trial in `experiments/` that leaves `worldwright/` untouched: a history subclass records reigns, houses and battles on seeds 9022, 9001 and 41, told in 1500 with no supernatural. A prototype library adds the house, conquest and liberation situations, one module group each of three alternatives, the claims `unbroken_line`, `restored_line` and `never_conquered`, ruler figures with ranked epithets, and two holy places, royal barrows and the battle chapel. Claims do not age yet.

Expectations:

1. Outcomes are untouched. Each history, minus `rulers` and the war `battles` detail, is byte-identical to generator 14's, and the library 2 lore built from it differs only in the history digest.
2. The record is consistent. Every succession crisis ends a reign at its polity in its decade. Every `died` ends where the polity drew a death. No two reigns overlap at one polity, and every living polity of two or more places has one open reign in 1500.
3. The record is cheap: under 100 KB compressed, under 1% of the history file, and generation less than 2% slower.
4. Sized from 9001, each world has 4,500–7,000 reigns, 10–40 houses reigning in 1500 with five or more reigns, and 50–150 conquests and liberations of the sizes above, so each cap of 12 binds.
5. Every predicate is both true and false on every world. `never_conquered` is mostly false, as on 9001, where it holds for 10 of 93.
6. Renaming every ruler of one house changes only the `slots` section, and the validator finds no truth mark at odds with the record.

Report these as failure readouts even if every expectation holds: reigns over 80 years, from capitals without subordinates; king lists made mostly of ten-year reigns; the share of conquests won by a lone city; liberations in the same decade as the conquest; the share of living polities too young for a king list; and restored lines with no earlier reign. Then the creator reads one house, one conquest and one liberation from each world.

## Open questions for the creator

1. **Record rulers in the history, or derive them in lore?** Lore could replay the draw, but only through the history's code and census. *Recommended:* the history, in a separate `rulers` section of a generator 15 whose outcomes match 14 byte for byte.
2. **Reigns, or persons?** *Recommended:* reigns by decade for now; a `ruler` stream for ages, kin and causes of death only if lore needs them.
3. **May rulers ever change outcomes?** *Recommended:* not now; any such change would be a history trial of its own.
4. **Holy places as lore entities whose power is belief, or as institutions in the history?** *Recommended:* lore entities; a temple that draws traffic would be a later history trial.
5. **Names for realms and houses?** *Recommended:* slots keyed to the capital and the house, filled by the naming languages.
