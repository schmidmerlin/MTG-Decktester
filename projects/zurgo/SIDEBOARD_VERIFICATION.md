# Zurgo sideboard verification

## Status

The submitted commander and maindeck remain unchanged. The testboard contains
50 nonland candidates. The 12 separately stored land candidates are outside
this verification and the exploratory input. Oracle snapshots are in
`sideboard_cards.json`; the card-by-card index and test references are in
`sideboard_review.csv` and `pilot_validation.json`.

44 candidates have focused Zurgo game-path checks registered. These are
specific exercised behaviours, not a proof of complete Magic rules support
or of effective use in normal games. The complete pool does not pass
preflight. No B3/B4 diagnostic games or card performance statistics were
produced. The runner deliberately stops before creating output on failure.

## Remaining blockers

The existing Python Lab opponents in `baseline_v06/Lab/core.py` represent
abstract resources and answers. They do not maintain opponent libraries,
individual hand cards, graveyard cards or a stack of identified spells with
colour information. The prescribed B3/B4 profiles were left unchanged.

| Card | Missing evidence and required support |
|---|---|
| Archivist of Oghma | Track actual opponent library searches and their cause; trigger only for opponents, then draw and gain life. |
| Dauthi Voidwalker | Track individual opposing cards and graveyard replacements with void counters; pay the tap/sacrifice cost and legally play a marked card. |
| Opposition Agent | Track opponent searches and the searching player's choices; exile found cards and permit legal play. Test an interrupted search window. |
| Pyroblast | Identify a spell or permanent and its colour. Permit legal nonblue targets but apply the effect only to blue objects. |
| Ragavan, Nimble Pilferer | Track the damaged player and their top card, exile it with correct duration and offer a legal cast; test dash and end-step return. Treasure alone is insufficient. |
| Red Elemental Blast | Distinguish its blue-only target restrictions from Pyroblast's conditional effect. Test both legal modes and illegal targets. |

The shared Ragavan registry entry was inspected. Its other-deck Treasure
test cannot establish the Zurgo exile/cast path. Deck-specific preflight
therefore uses the Zurgo registry rather than accepting that entry.
The attempted full preflight reports `ready: false`, the six names above,
and `test_error: null`. The selected pool must pass as a whole before
simulation. The 44-card subset passing does not clear this gate.

To close the gaps, add an explicit, reviewed representation of opponent
objects and search/stack events compatible with the existing profiles.
Validate the profile behaviour before and after that extension. Add
positive and negative tests through Zurgo's real casting and response
paths, including timing, target restrictions, costs and expiry. Then repeat
the complete preflight and the requested diagnostic. Do not substitute
unconditional Treasure, counter or draw effects for missing rules.

## Reproduction

From the repository root:

```sh
python -m unittest projects.zurgo.sideboard_path_tests projects.zurgo.sideboard_tests -q
python -m projects.zurgo.full_preflight
python -m projects.zurgo.sideboard_preflight --check
python -m projects.zurgo.run_sideboard --out /tmp/zurgo-sideboard-diagnostic
```

The first command passed 59 tests. Full preflight passed 96, 7 and 52
tests in its respective suites. The sideboard preflight exits 1 with the six
missing cards. The runner exits 1 with the same error before any games.
The subset of registered cards passes the executable registry check. An
Ojer test initially failed because the fixture tried to transform a tapped
land; the corrected fixture checks the next untapped opportunity.

## Proposed diagnostic after preflight passes

The prepared runner samples six distinct outgoing maindeck slots and six
distinct incoming testboard cards for each of eight variants. The commander
stays fixed. Main-deck lands remain eligible for removal, so the resulting
land count is recorded. Selection seeds are 2026122900–2026122907.
Each variant uses game seeds 23000–23007 against both existing B3 and B4
profiles, rotating seats by game index. This yields 64 games per bracket,
128 total, with a 30-round limit. Selection and game randomness are separate.

Save the variant lists and hashes, source fingerprints, outcomes and complete
event logs. Inspect natural access versus tutor access, cast and activation
events, targets, payment, response windows and effects in the logs. Review
all unusual decisions and failures, correct demonstrated errors, rerun
affected tests and repeat affected games. Limit and draw outcomes remain
separate. This small sample is for behaviour checks and cannot support
reliable card rankings. Extend coverage with additional variants under
`docs/SWAP_TESTS.md` only after the diagnostic is sound. No N300 is included.
