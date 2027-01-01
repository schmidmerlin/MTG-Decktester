# Zurgo integration status

Base: main at 204853764642dbf25fa06319fcc2718c9f78b1f6.
The older codex/zurgo-integration branch diverges from main. Its standalone
combat and land prototypes were reviewed. Selected land rules were adapted
to the existing Game state. No deck cards were changed.

## Verified so far

- Submitted input audit: 1 commander, 99 main, 96 distinct cards; basics
  Mountain 2, Plains 2, Swamp 3. Registry contains one row per distinct card.
  Modal DFCs, transforming cards and the Room are present in the snapshot.
- Conditional lands, typed fetch targets, shock payments and modal land
  faces use the existing Game board and mana payment code in focused tests.
  Exotic Orchard requires opponent land colours supplied by the table.
- Token creation/departure, delayed sacrifice, Reconnaissance, selected
  sacrifice costs, Mayhem Devil and selected attack triggers have focused
  state tests. These components are not yet called by the full game driver.

## Remaining work

- Implement and validate the casting driver, card-specific spell effects,
  protection and response windows, combat assignment and damage, opponent
  synchronization, and the deck policy.
- Complete attack and token cases including Mardu Siegebreaker and the
  legend rule, Firebender Ascension, Room doors, transformed cards, and
  precise trigger ordering and targeting. Current event helpers resolve
  restricted effects immediately and do not implement a stack.
- Register executable tests for every selected card in pilot_validation.json
  and connect the adapter to the B3/B4 tables. Preflight currently rejects
  execution deliberately.
- Run and inspect 10 diagnostic games, then longer validation. N300 for each
  bracket requires a validated model. No win rates or final reports exist.

## Follow-up milestone

The adapter's diagnostic_scenario now loads the submitted deck and calls
Game.run through game_path.py. The inherited turn loop performs land play,
draws and untapping. The scenario casts Zurgo with paid Mardu mana and
exercises declared attack, mobilize and end-step departure. The scenario
uses a fixed three-land opening and no opposing responses. It is a focused
integration test, not a pod simulation.

Command: python3 -m unittest discover -s projects/zurgo/tests
Result: 22 tests passed. The test exposed a missing black mana pip in the
legacy cost parser and the uninitialized land-drop tracker. Both are handled
in the Zurgo driver. Remaining work includes the complete card policy,
stack, blockers, opponent synchronization, protection and B3/B4 execution.
The production adapter remains fail-closed.

## Card coverage checkpoint

The pilot validation file now lists every distinct submitted card under
coverage. Partial entries identify narrow paths, not full readiness.
The four mana rocks have casting and source tests; the Talisman damage
test exercises coloured payment. Other entries remain pending.
Command: python3 -m unittest discover -s projects/zurgo/tests
Result: 28 tests passed. Full card interaction validation remains open.

## Additional partial paths

Engine pieces are cast through the scenario driver. Focused tests cover
casting, Adeline power, Purphoros and token doubling, and Altar mana.
Land pain and selected land abilities were added. Full interaction coverage
remains incomplete, including combat and opponent windows.
Command: python3 -m unittest discover -s projects/zurgo/tests
Result: 34 tests passed.
