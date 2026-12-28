# Package Discovery

Collect context for systematic exploration of cards that work together. The
primary observation is the pilot's battlefield immediately before a spell's
cast triggers resolve. This is a descriptive dataset. It does not by itself
establish the causal contribution of a permanent.

## Records

The opt-in recorder in `baseline_v06/engine/package_context.py` emits one
schema-1 record per game. The caller supplies game ID, bracket and outcome.
Each event has an increasing sequence number and the pilot's current turn.

- `spell_cast` contains the spell name and all observed pilot permanents at
  the cast boundary, after costs have been paid. Each permanent has a game-local
  ID, name, entry turn, age in turns, land/creature/token flags, tapped state
  and commander flag. The spell itself has not resolved.
- `permanent_entered` records the permanent and its entry turn. `cast_turn`
  is populated when a matching spell is resolving. Lands, tokens and other
  entries without a linked cast have a null cast turn.
- The runner also retains the pilot's recorded card access and played turns.
  Null access can mean no observed access. Preserve origin and turn when
  interpreting natural draws and tutors.

The current pilot models its own battlefield. Opponent permanents are outside
this dataset. Direct board mutations that bypass the instrumented methods may
miss entry events. A permanent's recorded entry turn is the engine's turn
field. Verify coverage for blink, reanimation, copied permanents and unusual
entry paths before interpreting those cases. A repeated ID is recorded once
as an entry, so repeated entries of the same object require a future hook.
The full cast snapshot still reflects the observed board.

## Running

Planning is the default. From the repository root

```sh
python3 projects/aragorn/tests/run_package_context.py --bracket both --start 120000 --games 100
python3 projects/aragorn/tests/run_package_context.py --bracket both --start 120000 --games 100 --execute --out /tmp/aragorn-package-01
python3 tools/package_analysis.py /tmp/aragorn-package-01/games.jsonl.gz /tmp/aragorn-package-01/pairs.csv
python3 tools/test_package_context.py
```

Choose a fresh seed range and output directory. The runner accepts 1–300 games
per bracket and records model fingerprints, outcomes and technical limits.
Use separate compatible batches for a larger collection. Game IDs must be
unique within each bracket when combining records. Do not pool different model
fingerprints. Technical limits and errors are excluded from the analysis.

## Analysis

For each ordered pair A and B, the tool uses the first cast of A in a game.
It compares the win rate when B was already on the board with the win rate
when B was absent at that cast. It reports both denominators and wins. Named
tokens are retained in the raw data and excluded from the pair table. The
same-turn and earlier-turn columns describe when B entered. Their win rates
are reported separately. The reverse pair B then A is a separate observation.

The first cast avoids counting a game repeatedly for a given pair. A card
with no observed co-presence has no pair row. A zero absent count has no absent
win rate. Cards never cast cannot contribute to this conditional comparison.
Inspect raw access data to study opportunities and uncast cards.

Before ranking packages, stratify by cast turn, bracket and commander presence,
show uncertainty and check support in both groups. Compare the four groups
for a separate game-level played-pair interaction analysis. Validate discoveries
on held-out games and account for searching many pairs. The supplied table is
an exploratory summary. It cannot establish that B caused the win or enabled A.
Actual mana, untap, draw and protection contributions need dedicated event hooks.
