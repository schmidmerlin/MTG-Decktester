# Card behaviour analysis prototype

One optional mode on the existing Zurgo sideboard pilot records normal seeded
games. It does not change the deck, pilot policy, opponents or draw order.

## Run

From the repository root

```sh
python3 -m projects.zurgo.run_analysis_logging --bracket B3 \
  --card 'Pitiless Plunderer' --games 24 --seed-start 540000 \
  --out /tmp/zurgo-plunderer-analysis
python3 -m projects.zurgo.analyze_behavior /tmp/zurgo-plunderer-analysis
python3 -m projects.zurgo.analyze_behavior /tmp/zurgo-plunderer-analysis \
  --seed 540020 --event analysis_main_choice --event trigger_resolved
```

Repeat `--card` for multiple submitted cards. An optional
`--trigger-event attack` starts detailed logging on the first matching
event even if the card has not been accessed. Output directories must be new.
The runner checks pool readiness before playing.

## What is recorded

Before first access or cast of a selected card, the logger keeps a compact
context of actions and decision snapshots. After the trigger, it keeps all
events emitted by the existing pilot and engine, including events for other
cards, until game end. It adds snapshots of main-phase options and scores,
chosen casts, sacrifices, declared attacks and trigger order. Snapshots include
the pilot's hand, current mana and public board. Future draws and library order
are never exposed. Token and Treasure creation are recorded explicitly.

Games without a trigger retain their outcome and seed in the output, with no
event trace. The manifest records the deck, settings and source hashes.
`games.jsonl` contains the traces and `summary.json` contains coverage and
outcomes. Inspect individual seeds with the analysis command.

## Limits

This is a diagnostic prototype. The main-phase hook records the options and
score actually considered by the pilot. It does not explain every rejected
card or enumerate all legal combat, priority and trigger-order alternatives.
Trigger order is observed after the choice. Existing engine events may omit
some effects, and an event with a target UID may lack a name. The logger
records emitted events, not a complete rules-level transcript. The Lab still
keeps its ordinary in-memory log during a game. Detailed output can be large.

Use a trace to form a hypothesis, then reproduce a suspicious interaction
with a deterministic game-path test. Compare expected legal triggers and
actual effects. Use fresh paired games to evaluate a changed pilot. Triggered
games are selected by access or event occurrence and their win rate is not an
unbiased estimate of a card's contribution. A small diagnostic run cannot
establish card strength.

## Verification

```sh
python3 -m unittest projects.zurgo.analysis_logging_tests -q
```

The focused tests compare observed and ordinary game paths in B3 and B4
and check trigger handling and untriggered-game retention.
