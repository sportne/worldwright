# Modular lore · design notes

Milestone 3 in the [project brief](project-brief.md) calls for compatible identities, shared histories and attributed accounts. This note records what the creator has decided, what prior work offers, and a proposed model. The model is a proposal for review. Prototypes tried its first layers on saved histories, and the generator writes their lore beside every history; see [Lore](research/record.md#lore) in the record.

## Decided by the creator

- Generation never depends on a language model. Every service lore needs, such as names, inscriptions or prose, has an authored provider with canned material. An optional model may stand in as the provider for a service; it receives the relevant facts, meets the same requirements, falls back to the library, and its accepted result is saved. Models may also help draft the corpus during development, for human review.
- Supernatural prevalence is a setting with three levels: none, magical realism and high. It may vary by place within a world.
- High supernatural may change what happened but not its outcome. A plague may become a magic war or an attack by demonic forces, a hamlet may die out for a supernatural reason, and a desert may be explained as the scar of an ancient working. The deaths, the abandonment and the desert stay as they are.
- Claims are told from the end of the history.
- The details along a lore path can be swapped: the names of the figures in an event, for example, can be replaced without breaking the rest.
- Lore is for downstream tools, such as Wayscribe, an encyclopedia or a game. It is saved as structured data; prose is one optional rendering.
- Lore may add located things, such as shrines, ruins and named landmarks.
- The first increment follows the brief: site identities such as a refugee community or a former mining village, a shared history linking several places, and contradictory accounts of one event.

## Prior work

| Source | What it solves | What Worldwright can use | Still needs an experiment |
| --- | --- | --- | --- |
| Ryan, *Curating Simulated Storyworlds* ([dissertation](https://escholarship.org/content/qt1340j5h2/qt1340j5h2.pdf)) | A simulation produces far more events than anyone cares about; its stories must be picked out of the record. | Treat the history ledger as raw material and lore as curation over it, not as more simulation. | Which of our events are worth curating. |
| Kreminski et al., Felt ([paper](https://mkremins.github.io/publications/Felt_SimpleStorySifter)) | Story sifting: authored queries find interesting event sequences in a simulation's history. | Situations as authored patterns over events, with roles bound to places and peoples. | Whether simple patterns find enough situations per world, and how many are dull. |
| Grinblat and Bucklew, mythic biographies in Caves of Qud ([paper](https://pcgworkshop.com/archive/grinblat2017subverting.pdf)) | The event is chosen first and a cause is rationalized afterwards from the state of the entities involved, using a replacement grammar. | A module may supply meaning or a cause for a simulated event, never a different event. | Rationalizations that stay consistent with the recorded history. |
| Storylets ([Short](https://emshort.blog/2019/11/29/storylets-you-want-them/)), Wildermyth's event database ([wiki](https://wildermyth.com/wiki/Event_design_philosophy)) | Authored fragments become eligible from facts about the current state, and one is picked among all that fit. | Modules with requirements, roles and a seeded choice among eligible modules. | Compatibility rules between modules on one site. |
| Talk of the Town ([chapter](https://www.gameaipro.com/GameAIPro3/GameAIPro3_Chapter37_Simulating_Character_Knowledge_Phenomena_in_Talk_of_the_Town.pdf)) | Characters hold beliefs, including wrong ones, learned from others. | Claims held by a speaker, separate from facts. | Whether peoples and places as speakers are enough, without individuals. |
| Dwarf Fortress legends export ([XML dump](https://dwarffortresswiki.org/index.php/XML_dump), [DFHack exportlegends](https://dfhack.readthedocs.io/en/latest/docs/tools/exportlegends.html)) | A generated world's figures, sites and events are exported as data that third-party viewers read. | Precedent for lore as a structured file for other tools. Long worlds exceed a gigabyte, so keep it compact. Relationships between figures are link records (`add hf hf link`), and viewers such as LegendsViewer-Next ([utilities](https://dwarffortresswiki.org/index.php/DF2014:Utilities)) draw family trees apart from the event list: kinship is a relation kept once. | A schema an independent reader can use. |
| Wikidata statements ([primer](https://www.mediawiki.org/wiki/Wikibase/DataModel/Primer)), CIDOC CRM attribute assignment ([E13](https://cidoc-crm.org/node/7771)) | Statements carry qualifiers, references and a rank, and are "about statements and their references", not truth. An attribute assignment records whose assertion a statement is. | A claim as a structured statement with a speaker, the facts it refers to, and qualifiers such as when it was first told. | Mapping our events and claims onto such a shape. |
| Vansina's floating gap ([summary](https://tofspot.blogspot.com/2012/01/three-hundred-years.html)), Assmann on communicative memory ([chapter](https://archiv.ub.uni-heidelberg.de/propylaeumdok/1774/1/Assmann_Communicative_and_cultural_memory_2008.pdf)) | Living memory reaches about 80 years. Beyond it, oral traditions keep origins and drop the middle; accounts fuse into origin time and culture heroes. | Rules for how accounts age: detail within three generations, origins kept, the middle forgotten. | Whether those rules give accounts worth reading. |
| Bohannan, Tiv genealogical charter ([abstract](https://scilit.com/publications/2be587ef69b0d012b7570f7290e8ecaf)), Barnes on structural amnesia ([chapter](https://www.cambridge.org/core/books/models-and-interpretations/postscript-structural-amnesia-1947-523/1AAA3CA220BD3FC89EECA4C797B9AC91)), Bimoba genealogies ([study](https://pmc.ncbi.nlm.nih.gov/articles/PMC3680464)) | Genealogies are told to back a present claim to land, kin or a case, and are reshaped to fit it. Links that no longer matter are forgotten, which keeps genealogies at a stable depth. | Descent is worth a claim only where the account can differ from the record. Otherwise it is a recorded relation, kept once: library 2 keeps a lineage as its situation and each place's parent. | Descent claims that are reshaped or forgotten once claims age. |
| Euhemerism ([overview](https://en.wikipedia.org/wiki/Euhemerism)) | The view that myths are real events and rulers distorted by retelling. | Turn simulated events into myth by aging their accounts. With no supernatural, this is the only source of the supernatural: belief. | Distortion rules that stay traceable to their event. |
| Magical realism ([overview](https://en.wikipedia.org/wiki/Magical_realism)) | The supernatural appears in a realistic world as ordinary, accepted without surprise. | A definition of the middle level. | Which supernatural facts fit it. |
| GURPS mana levels ([wiki](https://gurps.fandom.com/wiki/Mana)) | A setting picks a magic level from none to very high, and the level can vary by place. | Precedent for a world-level setting that places vary within. | What makes a place more or less supernatural. |
| Tracery ([paper](https://link.springer.com/10.1007/978-3-319-27036-4_14)), O'Leary's naming languages ([code](https://github.com/mewo2/naming-language), MIT; the old notes page is gone) | Authored text grammars, and distinct naming languages from sound inventories, syllable shapes, spelling and a stock of reused morphemes. One language per map; no related languages. | Prose and names without a model. tongues-v1 borrows the skewed choice of sounds and roots and the reuse of morphemes, written afresh. | Whether names read as distinct per people. |
| Sound-change appliers: Zompist's [SCA²](https://www.zompist.com/sca2.html), [Lexurgy](https://www.lexurgy.com/); World Forge ([repo](https://github.com/dhlevi/world-forge), no license found) | A daughter language is its parent's words after ordered, regular sound changes. World Forge gives each culture family a proto-language, daughters 2–6 shifts, and treats peoples of one family as kin. | A language tree that follows the recorded descent of peoples, so a refuge people's names echo the people it fled. Ideas only; no code or data copied. | Whether related peoples' names read as related yet distinct. |
| Dwarf Fortress myth and magic ([interview](https://www.pcgamer.com/dwarf-fortress-creator-tarn-adams-talks-about-simulating-the-most-complex-magic-system-ever)) | Generate a creation myth first and let magic follow from it. | A contrast: Worldwright derives myth from a history already simulated, so geography and history never depend on lore. | None for now. |

## Proposed model

Five layers, each built from the one before. Generator 15 has facts, situations, modules and claims in a first form, its history records rulers, and library 4 tells political memory: claims carry a speaker and a status but do not yet age, though a claim whose place is gone passes to a living people or is forgotten, and the supernatural level is always none. Rendering does not exist.

1. **Facts.** The history's events, places, peoples, polities and routes, with their IDs. Their outcomes are true by definition: who died, which places were abandoned, what the land is like. Nothing in lore contradicts an outcome. At high supernatural a module may replace what an event was, its nature and cause, and the replacement becomes the fact.
2. **Situations.** Authored patterns pick out sequences worth telling, and bind roles. A refuge origin is a raid that drove a place out, a refuge on hard ground, and its people still living centuries later. A feud chain runs from a raid through revenge to a settlement. A lost town grew into a city and was later abandoned. A disputed crossing changed polities several times.
3. **Modules.** Authored, versioned units with requirements on a situation or a site, roles, the supernatural levels they allow, and consequences. A consequence may be a derived fact the history never makes, such as a custom, a festival or a taboo, or a located entity, such as a shrine at the refuge, a treaty stone where the feud was settled, or a named trail. Compatibility rules say which modules may share a site. A seeded draw picks among eligible modules.
4. **Claims.** Who tells what. Each people or place with a stake in a situation holds a claim about it: a structured statement, the facts it refers to, and qualifiers such as when it was first told and how old it is. Claims age by rule. Within about 80 years of the present they keep names and numbers. Older claims survive only if something carries them, such as a site, a shrine, a people's origin or an unsettled feud. They then drift towards origin time and heroes, and the rest are forgotten. A fact no surviving claim describes, or one that claims contradict, is a mystery.
5. **Rendering.** Optional prose and names from authored grammars and per-people naming languages, keyed to claims and entities. A consumer may use them or its own.

### Swappable details

Every layer refers to places, peoples, figures and entities by ID, never by name. Modules may introduce figures the history has no record of, such as a founder, a chief who led the flight or the raider who burned the hamlet, each with an ID and a role. Surface details are slots bound separately from the structure: names, epithets, a deity, the supernatural agent behind an event, an artifact, or the wording of a custom. Each slot is filled by a provider, from the library or an optional model, with its own seed, so replacing one slot changes nothing else. A consumer can then swap all or many of the details along a path, from situation to modules to claims, and every claim still refers to the right figures and places.

### Supernatural levels

The level decides what may be a fact and what may only be believed. It changes no geography and no simulated outcome: one seed gives the same land, the same places and the same deaths at every level. Only what lore says happened differs. The world sets a level, and places vary around it.

- **None.** The supernatural exists only in claims. A shrine is real, and its power is belief. Myths are aged accounts of real events.
- **Magical realism.** A few supernatural facts exist, local and unexplained, and the people near them treat them as ordinary. They may explain recorded events but never contradict them: raiders never reached the refuge, and the hills are said to turn strangers around, which is true here.
- **High.** Supernatural beings, places and powers are facts and may be widespread, such as spirits bound to sites, cults with working rites, or lairs as located entities. They may also replace what an event was while keeping its outcome: the great plague becomes a war between workers of magic, a hamlet's dying out becomes a demon's doing, a desert becomes the scar of an ancient working.

### Output

A separate versioned lore file beside the history, referring to its IDs: situations, applied modules, figures and entities with locations, claims with speakers, slot bindings, and optional rendered text. The world records the module library version, the supernatural setting and the providers used, so a seed, generator version, library version and settings reproduce the same lore. Output from an optional model is saved, since it cannot be reproduced. A validator checks that every claim marked as true agrees with the facts, and that every entity's requirements hold at its location. Generator 14 writes this file as `lore.json.gz`, schema `worldwright-lore/1`, without rendered text. Its validator judges every claim's status again and requires a living speaker, but does not yet check entity requirements.

### Content

The module library lives in the repository as data, written or reviewed by the creator, with original text only. Development-time model drafts are marked until reviewed.

## First increment, proposed

On the six trial worlds of designs 38–40:

- Three site identities from the brief: a refugee community, a former mining village and a declining town. A religious centre needs belief, so it waits for the claims layer.
- One shared history: a feud chain or a founding lineage linking several places.
- Two contradictory claims about one raid that drove a place out, from the raiders' people and the refuge's people.

Measure how many places receive lore, how varied it is across worlds, whether any claim marked true contradicts the facts, and whether swapping every name along one path leaves its claims consistent. Then the creator reads a sample from each world. Rendering waits until the structured lore reads well.

## Open

- What makes a place more supernatural: marginal ground, ruins, old battlefields, distance from towns.
- Which events high supernatural may reinterpret, beyond plague, a hamlet dying out and a desert, and how often.
- How a consumer asks for swapped details: a new seed for a path, or its own values for chosen slots.
- Political and sacred memory: generator 15 records reigns and library 4 tells royal houses, conquests, liberations and holy places ([political and sacred memory](political-memory.md), designs 50, 51, 51b and 51c in the [record](research/record.md#lore)); adopted. Open: belief claims about holy places, and king lists that age.
