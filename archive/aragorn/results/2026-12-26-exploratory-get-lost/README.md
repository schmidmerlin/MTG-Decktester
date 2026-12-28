# Aragorn exploratory swaps · 2026-12-26

The reference main deck and commander were unchanged. The 19-card testboard
includes Get Lost. Each of 64 variants exchanged five uniformly sampled main
cards for five testboard cards, including lands. Each variant ran 48 attempts
per bracket, plus 48 reference attempts per bracket.

| Bracket | Reference wins / valid | Swaps wins / valid | Technical limits |
|---|---:|---:|---:|
| B3 | 26 / 47 (55.3%) | 1,649 / 3,037 (54.3%) | 36 |
| B4 | 9 / 47 (19.1%) | 612 / 3,066 (20.0%) | 7 |

Technical limits include the reference. They are excluded from win rates.
The reference sample is small. The two groups use different game seeds and
the swap pool includes simultaneous changes, so their difference is not a
causal estimate of the swaps.

[Sortable report](report.html) · [Card data](cards.csv) ·
[Draw sources](sources.csv) · [Composition](composition.csv) ·
[Run configuration](run.json) · [Variants](selection.json)

The card table pools compatible reference and swap games within each bracket.
Overall N counts games with the card in the deck. Drawn includes opening,
normal and extra draws. T4 counts natural access through turn four. Played
includes spells cast and lands played. Tutor access is separate. The coverage
flag uses Drawn N ≥ 100 and T4 N ≥ 40. Rank sum requires N ≥ 20 in each metric.
Wilson intervals and individual ranks are in the CSV.

The compressed `games.jsonl.gz` is the game-level analysis dataset. Each row
contains bracket, variant, seed, outcome and, for valid games, card entries
of the form [name, first-access record or null, played turn or null].
Missing card entries mean neither accessed nor played. Variant membership
is in selection.json. The source and ordinal are retained in the access record.
Only the first access is recorded. The dataset is not a full game action log.

The pilot and opponents are heuristic. Equipment, replacement effects and
stack interactions remain approximations. In particular, Skullclamp favours
immediately expendable tokens, Chaos Warp replacement is abstracted, and
transformed combat draws are estimated from aggregated damage. No cards were
automatically promoted or cut. See ../../tests/README.md for reproduction.
