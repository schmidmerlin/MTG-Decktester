# Sarkhan B3 preparation

Baseline: 99 main cards and Sarkhan, Soul Aflame. No approved changes.
The Scryfall snapshot contains 91 distinct names. Identity and Commander
legality checks passed. Snapshot refresh uses the project User-Agent.

## Implemented

- Initial copy, cost, dragon event and token replacement helpers
- Stacked generic cost reduction helpers
- Land and fetch rules and conditional mana helpers
- 17 focused unit tests passing locally
- B3 command entry and fail-closed preflight

## Remaining before N300

The full-deck pilot and its real game-path integration are not complete.
The helper tests do not establish readiness. Implement and validate all
remaining spells, permanents, combat triggers, mana activations, choices
and interactions. Register only verified game-path tests. Run logged
diagnostics and review sequencing, mulligans, combat and protection.
Complete preflight before running the authorised N300 B3 baseline.

## Planned budget

Up to 12 diagnostic games and 300 B3 baseline games. No swaps are
authorised at this stage. No statistical games have been run.

Run focused tests with `python -m unittest discover -s projects/sarkhan/tests -q`.
The B3 entry point currently exits with status 2 while validation is incomplete.
Read docs/REPORTING.md again before producing a report.
