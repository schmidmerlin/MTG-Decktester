# Zurgo integration status

The submitted list is preserved in deck.txt. The oracle snapshot is from
Scryfall's card API, retrieved 2026-12-29. The split Room name is normalized
when loading. The list contains 99 library cards and one commander.

## Implemented primitives

- attack_token_rules.py calculates a subset of attack, enter, death and
  sacrifice triggers, token multipliers and sacrifice eligibility. Unit tests
  cover selected positive and negative cases.
- mardu_land_rules.py handles land mana options, typed fetch targets and
  conditional entry. Unit tests cover representative conditions.

## Tactical policy prototype

combat_policy.py searches a bounded set of post-damage sacrifice and
Reconnaissance choices, including opponent damage, token departures,
mana expiring between phases and diminishing value of cards. Its numerical
weights are provisional. Seven focused tests exercise synthetic positions.
The policy needs a game adapter to supply legal actions and to resolve and
replan after each action. The search does not yet model full trigger stacks,
opponent responses, colored mana payments or all sacrifice synergies.

## Open integration

No Zurgo game adapter is installed. The primitives are not connected to
the Aragorn pilot or shared runner. They do not implement the stack, target
selection, complete card effects, mana payment or full game resolution.
The full card-by-card executable validation remains open. In particular,
mobilize delayed sacrifice, copied tokens, Room unlocking, transform cards,
combat damage, free spells, protection and sacrifice outlets need integration.
Do not use this state for win-rate estimates. Low B4 is the selected reference
profile; high B3 is a possible later comparison.
