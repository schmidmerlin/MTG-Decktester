# Combined exploratory plan

Planning only. No games or win rates were produced.

120 variants, eight swaps per side, 40 games per variant, B4. Land count is held constant. GC counts are unrestricted in this setup.

## Pilot rules still required

Complete and test these rules before running the full pool.

- Crop Rotation — Land sacrifice as additional cost and land search
- Cyclonic Rift — Overload and asymmetric permanent bounce
- Displacer Kitten — Noncreature cast triggers and blink ETB interactions
- Enlightened Tutor — Artifact/enchantment search to top of library
- Farewell — Modal exile sweeper
- Field of the Dead — Seven differently named lands and landfall tokens
- Force of Will — Alternative cost, blue-card exile and counter timing
- Gamble — Tutor to hand and random discard
- Gifts Ungiven — Distinct-name search and opponent selection
- Glacial Chasm — Land sacrifice, cumulative upkeep and combat restriction
- Grand Arbiter Augustin IV — Spell cost changes and opponent taxes
- Grim Monolith — Persistent tapped state and paid untap activation
- Humility — Continuous creature ability and power/toughness replacement
- Intuition — Three-card search and opponent choice
- Jeska's Will — Modal mana and exile-play access with commander condition
- Lion's Eye Diamond — Discard hand and restricted activation timing
- Mana Drain — Counter target spell and delayed mana
- Mana Vault — Persistent tapped state, upkeep payment and damage
- Mystical Tutor — Instant/sorcery search to top of library
- Narset, Parter of Veils — Loyalty activations and opponent draw restriction
- Natural Order — Green creature sacrifice and battlefield search
- Rhystic Study — Opponent spell triggers and mana-payment decisions
- Seedborn Muse — Untap permanents during opponent untap steps
- Smothering Tithe — Opponent draw triggers, payment and Treasure tokens
- Survival of the Fittest — Green mana and creature discard for creature search
- Sylvan Primordial — Each opponent permanent destruction and Forest searches
- Thassa's Oracle — Devotion and library-size alternate win condition
- The Tabernacle at Pendrell Vale — Creature upkeep costs and sacrifice/destruction timing
- Underworld Breach — Escape permissions, graveyard exile and repeated casting
- Worldly Tutor — Creature search to top of library

## Pilot development and smoke tests

Additional pilot hooks are in `combined_extended_rules.py`. The smoke test
`smoke_all_pending.py` injects each of the 56 pool cards into a diagnostic B4
game, with mana and a synthetic response window where needed. Results are in
`all_pool_smoke.json`. These games are not measurements of deck performance.

The smoke test checks execution only. It does not establish complete rules
correctness. In particular, continuous effects under Humility, opponent
choices and hand sizes, escape and exile permissions, combat damage
prevention, upkeep timing and stack interactions require targeted validation.
Do not mark a card ready solely because its smoke game ran.
