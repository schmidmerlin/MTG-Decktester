# Gandalf B3 random swaps

The fixed five-swap reference was used without changing the active deck.
Each game replaces one randomly selected eligible card with one candidate.
Candidates stop at 300 natural/fetch draws. Tutor and bounce access do not
count as draws. The top 20 were frozen using the preceding round's WR Drawn,
with lands, modal lands and previously protected interaction also excluded
from cuts. Ral was retained in the five fixed swaps but is eligible here.

The independent 300-game baseline has 138 wins (46.00%). It is not included
in the swap statistics. Swap games total 11,232, with 5,078 wins, 6,110 losses
and 44 turn limits. Limits count as non-wins in conditional rates and are
reported separately. Each candidate has 300 Drawn observations. Played and
T4 have separate denominators.

The new candidates are screened by WR Drawn. The rates are conditional on
access and reflect game length and random cuts. They do not establish causal
improvement over the baseline. The last implementation corrections postdate
the older ranking used to freeze the top 20. Tutor metrics were not captured.
The raw compressed logs contain seeds, cuts, outcomes and observed card sets.
