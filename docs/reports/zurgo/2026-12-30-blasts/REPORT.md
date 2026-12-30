# Zurgo Blast behaviour review

24 seeds per bracket and variant, with seats rotated. Reference is
b4-36-sequential; each Blast replaces Dolmen Gate separately. The same
reference list is used in B3 and B4. Seeds 5610000000–5610000023.
The selected-card logger retains context and decisions after access.

| Bracket | Card | Access | Cast attempts | Resolved targets | Wins |
|---|---|---:|---:|---:|---:|
| B3 | Pyroblast | 5 | 2 | 2 | 13/24 |
| B3 | Red Elemental Blast | 5 | 2 | 2 | 13/24 |
| B4 | Pyroblast | 4 | 3 | 2 | 6/24 |
| B4 | Red Elemental Blast | 4 | 3 | 2 | 6/24 |

B3 reference 13/24; B4 reference 6/24. B4 Pyroblast 6/24.
One B4 cast per Blast was countered by Negate. No stack-response
opportunity was observed in this sample. Both variants share seeds and
are not independent evidence.

## Finding and correction

The autonomous Pyroblast pilot could select the first legal nonblue
object despite having a blue target. The pilot now ranks blue permanents
by board threat and role. Explicit legal targets remain supported.

Resolved targets included a blue mana rock and a blue unit in B3,
Mystic Remora and a blue unit in B4. These are Lab role proxies. This
sample cannot establish a win-rate effect or optimal timing. The pilot
still primarily casts proactively in its main phase. Named counter
windows have deterministic coverage, but need more natural occurrences
for a behavioural conclusion.

## Reproduction

`python -m projects.zurgo.run_blast_behavior --out /tmp/zurgo-blasts-new --games 24`

The JSONL includes full selected-card context and decisions. No N300
was run. Regression tests passed (179).
