# Aragorn B4 Package Discovery

The current Aragorn list was tested unchanged in B4. The 2,000-game sample
was extended by 3,000 games using the same model and consecutive seeds.
There were 1,117 wins, 3,877 losses and 6 technical limits. Valid deck WR was
22.37%. No sideboard swaps were tested. Collection stopped at 5,000.

## Findings

The model used 53,822 first-cast observations, with game-level weighting.
It produced 208 overlapping candidate groups. 137 had at least 20 observed
contexts containing the group. These counts are not confirmation of synergy.

Of 4,121 directed relationships eligible in both independent batches, 2,004
had matching coefficient signs. Only 9 of the 20 strongest relationships
from the first 2,000 games retained their sign in the additional 3,000.
The sample is insufficient for a reliable general ranking of specific groups.

Jetmir cast with Aragorn present was a promising hypothesis. The directed
coefficient was +0.78 in the first sample and +0.60 in the extension, with
257 and 349 present observations. These are regularised log-odds coefficients,
not win-rate increases or causal effects.

The highest-scoring three-card group, Archivist of Oghma / Kinnan / Llanowar
Elves, appeared in 38 cast contexts and won 30 of those games. This group
was selected from many alternatives and has no independent confirmation.
Its ranking should not guide a deck change.

## Method and limitations

At each cast, the collector stores changes in observed non-token permanent
presence plus spell name, turn, spell number, creature count, creature power
and land count. Entries and exits are observed at cast boundaries. Their
observed turn can lag the actual transition. Transient changes between casts
are invisible. Tokens contribute to creature count and power, but token
identities are not tracked. Opponent permanents are not modelled.

The model uses the first cast of each card per game. Regularised logistic
regression includes card identities, board counts, turn, spell number,
card-specific creature/power terms and directed card-by-permanent terms.
Repeated outcomes within a game are downweighted. Coefficients are descriptive
and can reflect selection, correlated board states and pilot decisions.

The network averages available directed coefficients into signed edges after
split-sign screening. Overlapping groups are positive cliques of 3–5 cards.
Cross-group negative links are exploratory. Missing edges are unknown.
The initial 2,000 and additional 3,000 games provide an independent sign
check, but no correction for all searched relationships is claimed.

## Sideboard use

Unplayed cards cannot be evaluated from this fixed-list sample. Use the
network to identify a few plausible packages and conflicts, then test only
specific replacements. A full 15-by-99 matrix would require 1,485 variants,
or 445,500 games at 300 per variant before baseline games. A targeted 3-by-3
screen at 300 games per variant costs 2,700 games. Use matched seeds where
possible and separate land-count changes. Combined swaps require separate
validation if there is a concrete interaction hypothesis.

Land-neutral screening would exclude the 36 land-capable mainboard cards,
leaving at most 945 variants and 283,500 games at 300 per variant.
