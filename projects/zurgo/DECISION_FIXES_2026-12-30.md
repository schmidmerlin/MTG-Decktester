# Zurgo pilot decision corrections · 2026-12-30

Scope: own-deck pilot and its card resolution only. Shared engine, opponents
and the 36-land reference list are unchanged.

## Changes

- Mardu keeps an exiled commander in exile. Casting from the command zone
  now requires the commander actually to be there. The link tracks the
  exile incarnation and expires when the card changes zones. Return happens
  immediately when Mardu leaves. Copies are sacrificed at the next end step.
- Mardu prefers useful nonlegendary copies or useful entry effects. Zurgo
  remains a legal choice when appropriate. The choice is a heuristic.
- Untimely's combat mode considers legal blockers controlled by attacked
  players. It no longer spends the spell on unrelated players' creatures.
- Deflecting Swat can protect the commander even when its board value is
  below the old threshold. A legal alternative is required before casting.
- Yawgmoth can sacrifice expendable non-token creatures and repeat activations
  within the current board and life budget. Sephiroth also considers
  expendable non-tokens and avoids expensive sacrifices. The transformed
  attack sacrifices only creatures selected by the pilot.
- Attack triggers are ordered so Redoubled Stormsinger can see tokens
  produced by earlier triggers, including Caesar. Caesar can sacrifice a
  non-token and only counts creature tokens for damage. Isshin and Pitiless
  showed no demonstrated defect in the previous study and were left alone.

## Evidence and limits

Focused tests: 136 tests across decision_regression_tests, full_tests,
integration_tests, pilot_review_tests and sideboard_path_tests. A deterministic
Mardu audit confirms exile before departure and one battlefield commander
afterwards. The new decision tests cover stale links, absent sources,
commander casting, copies, blockers, trigger order and sacrifice decisions.

A 24-game B4 diagnostic with seeds 5200000000–5200000023 produced 5 wins,
17 losses and 2 round limits. This is a smoke test, not an estimate of the
change in card strength. No N300 or paired comparison was run. Earlier
reports belong to the earlier pilot and must not be pooled with these games.
A future paired comparison should use the same deck, opponents and seeds
for both pilot versions. Prioritise Mardu, Untimely and the sacrifice outlets.
