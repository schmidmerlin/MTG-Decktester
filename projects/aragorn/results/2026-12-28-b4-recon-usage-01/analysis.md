# Reconnaissance usage audit

Replay of the 600 seeds per arm from the corrected Reconnaissance review.
All 3,000 outcomes matched the original run. No new seeds or pilot changes.
Technical limits are excluded from the following counts.

## Casting and mana

| Configuration | Casts | Before combat | After combat | Floating mana left | Unrestricted capacity left |
|---|---:|---:|---:|---:|---:|
| A2 new, Alarm replaced | 102 | 95 | 7 | 6 | 60 |
| D1 new, Arcane Denial replaced | 117 | 114 | 3 | 19 | 76 |

Capacity is an upper bound on unused unrestricted mana sources plus floating
mana after payment, before resolution. It does not mean the pilot had no
better use for that mana. Both rows include 599 valid games.

## Combat

| Configuration | Old attackers / combats with Recon | New attackers / combats with Recon |
|---|---:|---:|
| A2 | 1010 / 429 | 1148 / 433 |
| D1 | 1281 / 479 | 1307 / 483 |

Counts are declared attackers at the pilot's attack hook. The number of
combats differs because the policies can change subsequent play. These
conditional averages are descriptive.

| New policy | Withdrawals | Games with withdrawal | Postcombat untaps | Mana activations after untap | Games with such mana use |
|---|---:|---:|---:|---:|---:|
| A2 | 27 | 14 | 354 | 3 | 2 |
| D1 | 14 | 9 | 386 | 8 | 5 |

Across both configurations there were 41 withdrawals in 23 game instances
with 219 casts. These are separate test arms, so the game instances can share
seeds. The pilot generated 5 and 9 mana respectively from sources marked
as returned by Reconnaissance. Generation need not equal net spending.

## Why the win rates differ

| New configuration | Recon cast in swap | Pairs | Original wins | Swap wins | Original-only wins | Swap-only wins |
|---|---|---:|---:|---:|---:|---:|
| A2 | Yes | 101 | 31 | 21 | 14 | 4 |
| A2 | No | 497 | 92 | 92 | 0 | 0 |
| D1 | Yes | 116 | 43 | 34 | 14 | 5 |
| D1 | No | 482 | 80 | 80 | 0 | 0 |

These are complete paired seeds and therefore exclude a further incomplete
pair in each cast group. Every observed discordant win occurred in a seed
where the swap cast Reconnaissance. This does not isolate its causal effect:
the original list has a different card in that slot, and conditioning on
casting is affected by game development. The earlier package experiment had
negative casting priority and did not play Reconnaissance. Its A2/D1 results
cannot measure its ability.

Reproduce with audit_recon_usage.py using the original review directory as
--source, then summarize_recon_usage.py with the audit and source directories.

[Summary data](summary.json)
