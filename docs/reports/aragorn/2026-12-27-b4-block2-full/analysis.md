# Full B4 block-2 run

- 4,276 valid games, 722 wins, 3,554 losses, 16.88% wins. No draws, limits or errors.
- 350 distinct deck blocks, 10 swaps each. Mean 2.40 natural draws per inserted card per block, including batch overshoot.
- All 82 testboard cards reached Drawn N ≥ 100 and T4 N ≥ 40. Drawn N ranged from 100 to 110; T4 N from 44 to 72.
- 87 of 99 original maindeck cards were removed at least once. Twelve were never removed and 24 removed cards had fewer than 100 removal games. Individual cut effects remain weakly identified.
- The existing regularised regression with 60 variant-bootstrap repeats produced 2 Strong, 167 Uncertain and 12 Unassessed among 181 non-commander cards. The commander is Unassessed. Strong tags for Force of Will and Gamble are provisional model associations. No Weak tags were produced. No changes are approved.
- The selection prioritises undercovered testboard cards and fills spare slots at random. It does not use wins. Adaptive sampling and shared cards can affect uncertainty. Conditional WR and model tags are not causal replacement effects.
- Previous rotating run: 5,552 attempts, 8 active swaps, 82/82 coverage. Different sampling and swap counts prevent a clean efficiency comparison. The prior fixed run and the threshold pilot remain separate.

[Previous rotating report](https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-rotating-exploratory/report.html)
