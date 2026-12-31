# Zurgo B4 — individual GC replacements

The unchanged 36-land reference and four candidates (Jeska's Will, Bolas's Citadel,
Orcish Bowmasters, Gamble) were tested with the existing Python engine and current
Zurgo tutor pilot. All 46 eligible nonland cuts were tested individually. Lands,
the reference's top 20 Drawn cards and Teferi's Protection were protected.
The commander was never a cut. No deck changes were approved or applied.

## Design and limitations

184 pairs × 24 attempts, one shared 124-attempt reference and four fresh
100-attempt confirmations = 4,940 attempts. Seeds and seats are paired against
the reference. The first 24 seeds screen all pairs. One leader per GC was
selected by paired deck win-rate difference, with shrunken incoming Drawn WR
as a tie-break. The next 100 seeds were used for confirmation. The reference is
shared, so comparisons across candidates are correlated. The four limits
are excluded from win-rate denominators. Drawn, Played and T4 are conditional
card metrics, not causal estimates. Fetched lands count as Drawn and Played;
non-fetch tutor access is tracked separately. The card table pools compatible
games only when the card was in the starting list.

Screening is noisy, especially for conditional card metrics. Selecting the
largest of 46 estimates creates selection bias. Confirmation intervals are
approximate paired 95% intervals, unadjusted for multiple comparisons. None
excludes zero. These are candidates for further review, not proven upgrades.
Only the screen leader for each GC was confirmed. Cutting Gravecrawler or
Sephiroth can remove combo or sacrifice support and deserves particular care.
The two Firebender replacements compete for the same slot. Check the intended
three-GC limit before applying any change.

## Fresh confirmation

| In | Out | Deck Δ pp | 95% interval pp | Drawn wins/N | Played wins/N |
|---|---|---:|---|---|---|
| Jeska's Will | Firebender Ascension | +1.0 | −2.4 to +4.4 | 4/18 | 3/15 |
| Bolas's Citadel | Firebender Ascension | +2.0 | −1.9 to +5.9 | 5/18 | 4/7 |
| Orcish Bowmasters | Gravecrawler | −1.0 | −3.0 to +1.0 | 5/13 | 4/10 |
| Gamble | Sephiroth, Fabled SOLDIER | +1.0 | −1.0 to +3.0 | 6/13 | 4/10 |

Bolas has the highest observed deck difference among the confirmed swaps,
with only seven played observations. Jeska's Will has weak conditional
observations in this confirmation. Orcish's negative deck difference and
Gravecrawler's role argue against that cut. Gamble's small positive difference
does not establish that losing Sephiroth is worthwhile. The full 184-pair
screen is in pairs.csv, including all conditional metrics and paired intervals.
