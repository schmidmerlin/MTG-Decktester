# Package Discovery

## Collection requirement

Use a compact event log for a small, configurable set of candidate permanents.
Choose the package before the run. Include the commander when relevant.
Record all pilot spell casts so non-permanent spells can be analysed too.
Do not store full battlefield snapshots, battlefield age or turn-by-turn state.

Each game has a unique ID, bracket, outcome and model fingerprint. Within a
game, use an increasing event sequence to preserve order within a turn.

- `spell_cast` records the card name, pilot turn and the pilot's cumulative
  spell number for the game. Count actual casts, including the commander and
  recasts. Copies that are not cast do not increment the number.
- `permanent_entered` records the selected permanent's name, game-local
  instance ID, entry turn and event sequence. Link to its spell number when
  the entry can be linked to a cast. Lands, tokens and other entries without
  a cast have no linked spell number.
- `permanent_left` records the instance ID, turn and event sequence whenever
  a selected permanent leaves the battlefield. A returning permanent gets a
  new instance ID or a distinct entry occurrence. Record the exit reason when
  readily available.

A cast is recorded even if the spell is countered. A permanent is considered
present only after an observed entry and before its next observed exit.
Casting a permanent spell alone does not establish battlefield presence.
For a spell cast, reconstruct the selected permanents active immediately
before that cast. Event order resolves multiple actions within the same turn.
A missing or unobserved transition makes presence unknown, rather than absent.
Validate coverage of sacrifices, destruction, exile, bounce and repeated entry.

## Example

Bloom Tender is cast on turn 2 as the pilot's second spell. Record the cast
with turn 2 and spell number 2, then record its entry with its instance ID.
Intruder Alarm is cast on turn 10 as spell 20. If Bloom Tender has entered
and no exit was recorded before that cast, it is present for that observation.
If it left on turn 6, it is absent. If it was countered, it never entered.
The same check applies when spell 20 is an instant or sorcery.

## Analysis

For each selected permanent B and spell A, compare game outcomes when B
was present versus absent at A's first cast in the game. Show wins and game
counts for both groups, bracket, cast turn and spell number. Analyse later
casts separately if useful. The reverse order is a separate observation.
Keep unknown presence separate. Retain the raw events for sequencing checks.

This is a descriptive association. Cast timing, game length and board state
can influence the groups. Check uncertainty and validate promising packages
on held-out games. Individual ability contributions require additional hooks.

## Implementation status

The existing schema-1 recorder and runner use full snapshots and battlefield
age. They are historical implementations and do not yet meet this compact
event-log requirement. Update and validate them before using them for new
Package Discovery runs. No new simulation is implied by this specification.
