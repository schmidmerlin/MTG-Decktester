# Aragorn B4 — Reconnaissance pilot correction

The previous pilot had no positive casting priority for Reconnaissance. A
600-seed audit with that policy recorded zero casts. The A2/D1 estimates from
the earlier package report should not be used to evaluate Reconnaissance.
The first retest was discarded for the same reason.

The corrected policy casts Reconnaissance when appropriate, considers safe
attacks by mana creatures, and withdraws threatened attackers before modeled
combat damage. The existing end-of-combat untap remains. The shared combat
hook reverses provisional damage for a withdrawn attacker. The blocker remains
in combat. Deck-specific decisions live in projects/aragorn/recon_policy.py.

## Results

600 paired seeds per arm, with technical limits excluded. R0 is unchanged.
A2 replaces Intruder Alarm. D1 replaces Arcane Denial and retains Alarm.
Old and new refer to combat policies; both now have the corrected cast priority.

| Arm | Wins / valid | Win rate | Games with Recon cast |
|---|---:|---:|---:|
| R0 | 123/598 | 20.57% | 0 |
| A2 old | 114/599 | 19.03% | 102 |
| A2 new | 114/599 | 19.03% | 102 |
| D1 old | 116/599 | 19.37% | 117 |
| D1 new | 114/599 | 19.03% | 117 |

New minus old is 0.00 pp for A2 and −0.33 pp for D1. D1's paired 95% interval
is approximately −0.80 to +0.13 pp. No discordant win outcomes were observed
for A2, which does not establish equivalence. New A2 and D1 versus R0 were
−1.67 and −1.51 pp respectively. These are model results, not proof of
real-world card strength.

The new pilot withdrew 27 and 14 attackers in A2 and D1 respectively. It
recorded 354 and 386 postcombat untaps. Mana generated from these returned
sources was 5 and 9 respectively. These are event totals; generated mana is
not necessarily spent. The pilot still abstracts blockers and cannot fully
model responding to targeted removal. It does not establish that every
untap provided incremental mana.

Keep the active deck unchanged. These results do not support adding
Reconnaissance in either tested slot. The comparison against old combat
behaviour does not show a win-rate improvement.

Reproduce with run_recon_review.py and report_recon_review.py in the project
tests directory. The completed run uses the same seed and opponent schedule
in each arm. Results are paired by index, with approximate unadjusted
intervals. Targeted tests cover priority, pre-damage withdrawal, surviving
blockers and postcombat mana attribution.
