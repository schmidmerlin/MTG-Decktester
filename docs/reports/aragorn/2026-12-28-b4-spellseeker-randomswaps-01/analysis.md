# Aragorn B4 — Spellseeker random swaps

Reference retains Bloom Tender and Kinnan, with Jeska’s Will for Aura Shards and Spellseeker for Heronblade Elite.
Sixteen random four-swap blocks preserve land count. Each has a paired version replacing one additional random nonland with a remaining land.
All mainboard slots except the commander can be selected. The saved candidate pool is used.

| Arm | Wins / valid | WR |
|---|---:|---:|
| reference | 73/300 | 24.33% |
| neutral | 1160/4798 | 24.18% |
| plus_land | 1137/4793 | 23.72% |

| Paired contrast | Δ pp | 95% interval | Valid pairs |
|---|---:|---:|---:|
| neutral_vs_reference | -0.15 | [-4.63, +4.32] | 4798 |
| land_vs_neutral | -0.40 | [-1.67, +0.86] | 4791 |
| plus_vs_reference | -0.56 | [-5.09, +3.97] | 4793 |

Intervals cluster by the 300 shared seeds and condition on the 16 sampled deck pairs. Card-level rates reflect overlapping multi-swaps and cannot isolate individual effects. The +1-land contrast also removes an additional random nonland.

[Interactive report](report.html) · [Card metrics](cards.csv) · [Summary and blocks](summary.json) · [Deck versions](versions.json)
