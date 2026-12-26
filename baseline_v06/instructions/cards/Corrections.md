# Reusable card corrections

Implemented and checked in this snapshot:
- Galadriel, Light of Valinor: another creature entering, at most each of three modes once per turn per object, green mana, counters, and scry then draw. Roaming Throne names Human in this pilot and does not double this Elf trigger.
- Selvala, Heart of the Wilds: green activation cost plus tap, summoning sickness, greatest friendly power for mana, global strict greatest-power comparison for draw, including opponents benefiting. Kinnan adds one mana. Fixed pilot allocation heuristics can be improved.
- Yavimaya: battlefield lands gain green mana, Hushwood's Forest check succeeds, fetch targets in the library do not acquire Forest. Source restrictions are handled by the pilot adapter.
- Bloodstained Mire: searches existing Swamp or Mountain types and pays life.
- Lightning Greaves: haste can enable mana activation before combat, then equip for postcombat protection.

Retrieved later Kastral directions, pending source-level import:
- Ephemerate rebound is optional and should reassess ETB benefits.
- Clever Concealment needs convoke, real phasing and appropriate available protection tracking.
- Mirror Entity temporarily changes creature types.
- Yorion should evaluate all relevant nonland permanents and resetting counters/ETBs.
- Kastral/proliferate ordering should distribute counters before proliferating.
These are instructions, not verified implementation in this release.

Sources were retrieved from Kastral_V28_Study.zip and Kastral_V29_Results.zip, plus the named Kastral conversation. Galadriel and Selvala rules were checked against published card text. Never apply deck-specific Human or Bird assumptions as universal card rules.
