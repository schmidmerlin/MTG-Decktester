# Board Context Review

> Optional historical instrumentation and planning notes. For analytical decisions follow [Group Hypothesis Review](GROUP_HYPOTHESIS_REVIEW.md).

Command name `Board Context Review Request`.

This optional step establishes a fixed-deck reference before interpreting swaps.
It does not change the deck or start games automatically.

## Baseline design

Run B3 and B4 separately with the identical unchanged list, pilot and documented
opponent profiles. Pair seeds and seats where possible. Keep the commander
separate. Target 1,000 natural draws and 150 early (through own turn 4)
observations per mainboard card. Stop when all targets are met or the explicit
game budget is exhausted. Report undercovered cards, limits and errors.
The default planning budget is 40,000 games per bracket. This is a ceiling,
not a guarantee of coverage. Record model, deck, settings and seed fingerprints
before execution. Sideboard cards require a separate swap cohort.

Plan only with `python3 tools/board_context_baseline.py --bracket B4`.
No execution command is enabled by this planner.

## Observations

The opt-in `board_context.observe_board` context manager wraps common pilot
methods and restores them on exit. Attach after pilot rules are installed
and use one recorder per game in each worker. It records before/after pilot
board snapshots, permanent IDs, life, commander presence, cast/entry/combat
boundaries and payment sources. Output goes to a caller-supplied sink.
It never changes the default simulation path.

This is partial instrumentation. The optional `observe_removals` hook records successful pilot removals
with the adapter-provided mode and cause. Overridden methods that bypass the
common methods, opponent permanents, individual triggered ability identities
and actual floating-mana attribution need dedicated hooks.
Life differences between snapshots cannot be attributed to a specific ability.
Nested events may overlap. Validate coverage before interpreting package data.

## Analysis

Report Drawn, Played and T4 with N and uncertainty, separately from deck WR.
Compare pairs and packages with both, one or neither present and played.
Condition on bracket, turn, mana, board state and commander presence. Record
opportunities and removals, including cases where a card was never cast.
Co-play is descriptive and biased by survival and game length. Individual
ability contributions require separately authorized interventions.
