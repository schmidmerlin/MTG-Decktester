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
