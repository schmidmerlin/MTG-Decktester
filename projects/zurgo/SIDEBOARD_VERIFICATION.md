# Zurgo sideboard verification

## Status

All 50 testboard cards have registered executable game-path tests. The
separate 12 land candidates remain outside the testboard. The submitted
commander and 99-card maindeck are unchanged. See
`pilot_validation.json`, `sideboard_review.csv` and
`sideboard_cards.json` for tests, card identities and Oracle snapshots.

The last six cards were tested using explicit opponent objects on the
Zurgo B3/B4 pilot. Their registry entries carry a scope note. Tests cover
search and search control, exile permissions and casting known cards,
graveyard replacement, dash and combat exile, blue and nonblue spells,
permanent targeting, hexproof, indestructible and timing.

## Important modelling limitation

The existing abstract Lab opponents do not generate identified library
searches, top cards or coloured spells. The explicit interaction fixtures
exercise these paths, but the normal profiles do not supply all of these
objects. Exiled foreign cards can be played only when their rules are
implemented in the Zurgo card data. Do not interpret absent triggers in
the diagnostic as evidence of weak cards. The opponent profiles and rates
were kept unchanged. A representative opponent-object source and
calibration would be needed to evaluate these interactions in ordinary
games.

## Tests

```sh
python -m unittest projects.zurgo.opponent_path_tests projects.zurgo.sideboard_path_tests projects.zurgo.sideboard_tests -q
python -m projects.zurgo.full_preflight
python -m projects.zurgo.sideboard_preflight --check
python -m projects.zurgo.run_sideboard --out /tmp/zurgo-sideboard-diagnostic
```

81 focused tests passed. Full preflight suites passed 96, 7 and 52 tests.
The selected-pool preflight passed. During development the tests caught
an invalid hexproof target, missing timing initialization in the fixture
and a second `play_main` definition hiding the exile-play hook. These were
corrected and the tests rerun.

## Diagnostic

Results are in `results/2026-12-29-sideboard-diagnostic/`. The selection,
source fingerprints, outcome and per-card event counts are stored with
the report. Eight variants each exchange six random slots for six
testboard cards. Seeds 23000–23007 are paired across variants and brackets,
with rotating seats and a 30-round limit. Main lands can be removed; the
variants contained 31–33 lands. Selection seeds and deck hashes are in
`selection.json`.

| Bracket | Wins | Losses | Limits |
|---|---:|---:|---:|
| B3 | 27 | 37 | 0 |
| B4 | 9 | 54 | 1 |

The run is a behaviour diagnostic, with repeated game seeds across variants.
Access counts include tutor and other access sources. They count events.
No reliable card ranking follows from this sample.

For the six newly tested cards, Opposition Agent resolved once in B3 and
twice in B4. Ragavan resolved once in each bracket.
No identified opponent search, card-zone event or coloured-spell response
occurred in the ordinary games. The targeted tests supply that missing
interaction evidence. In particular the two blasts were not cast, and
Archivist was accessed but not cast. Review `diagnostic_cards.csv` for exact counts.

Raw event logs were inspected locally and are not included in the public
report. Reproduce them with the command above and a fresh output directory.
No N300 was run.

## Review correction

A second review found that the pilot did not choose Ragavan's dash and
Dauthi Voidwalker lacked shadow in the actual combat traits. Archivist
also had no end-step flash policy. The Zurgo adapter now handles these
decisions and traits, with five additional pilot and combat tests.
The new run is in `results/2026-12-29-sideboard-review-v2/`. The earlier
run remains a historical result for the previous code version.

The second 128-game diagnostic returned B3 27 wins and 37 losses,
B4 9 wins, 54 losses and 1 limit. The opponent-object limitation above
remains. The explicit fixtures validate the implemented interactions;
ordinary games still cannot establish search or coloured-spell frequency.

## Ragavan pilot decision

The pilot now defaults to the permanent R cast. Dash is considered when
an unblocked hit adds a Grim Hireling or Professional Face-Breaker trigger,
when it can be lethal, or when a late-game empty hand makes immediate
access valuable and no other attacker can connect. The pilot checks
attack taxes, legal blockers, damage prevention, protection mana and
other spells made uncastable by the extra mana. These are estimates from
the current board. The combat assignment may still differ.

The new decision is covered by focused normal/dash, competing-spell,
protection, lethal, empty-hand and prevention tests. Earlier diagnostic
results precede this change and must remain separate. Run a new small
diagnostic before starting exploratory evaluation.
