# Gandalf B3 · Fetch-Retest

3,900 games: Alpha and 12 single-land replacements, 300 games per arm.
The same seeds and seat schedule were used in every arm. Each comparison
has 299 valid pairs and one excluded limit. Hall of Echoes stays protected.
No deck changes were adopted.

The six fetches were tested separately against Three Tree City and Mystic
Monastery. None improved the paired deck win rate. All approximate 95%
intervals include zero. Candidate Drawn N is 203 across the two arms, not 300.
The arms share seeds, so observations are correlated. The pooled card
statistics are descriptive. See comparison.json for paired results and
arm_cards.csv for per-arm card metrics.

## Fetch use

Across the 12 variants, the incoming fetches were activated 847 times.
Raugrin Triome was fetched 505 times, including 225 times on turn one.
These are repeated observations across correlated arms. The pilot's target
selection prioritizes colors in hand and does not explicitly optimize
untapped mana for the current turn. The logs do not establish that an
untapped alternative was available on every such occasion.

## Next steps

1. Prefer a focused pilot diagnosis of fetch choices before further land swaps.
2. If the pilot is satisfactory, retain Alpha. A fresh targeted comparison can
   revisit Bloodstained Mire or Wooded Foothills if the mana requirements change.
3. Test combined fetches only after a clear reason to change the baseline.
   No combined configuration was tested here.
