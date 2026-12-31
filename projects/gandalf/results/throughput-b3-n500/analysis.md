# Gandalf B3 — N500 three-swap exploration

26 variants, 500 games each. Three nonland slots changed per variant. Each of
26 incoming cards appears in three variants. Selection is balanced without using
outcomes. The 60 distinct removed cards preserve land count and B3 legality.
Seeds 997000–997499 and seats are shared across variants. 3,116 wins, 9,772
losses and 112 limits. No active deck changes.

All incoming cards have at least 422 natural Drawn observations; the removed
cards have at least 3,277 when present. Drawn includes fetch access, once per
game. Played and T4 are separate metrics. Selection and tutor access are
excluded from Drawn. Limits are excluded from card WR denominators.

Ridge logistic regression uses starting deck composition, seat and opponent
composition to estimate relative associations with wins. Penalty 4, 60
shared-seed bootstrap replicates. Model pp values are contrasts at the
reference intercept, not causal one-for-one effects. The fixed-size swaps,
26 distinct compositions and many correlated card indicators limit
identification. Bootstrap intervals do not capture variation over new
swap designs or unmodelled interactions. Drawn WR is conditional on drawing,
and is affected by game length and other cards.

Kwain and Expressive Iteration have positive model stability intervals.
Baral, Inspired Ultimatum and Stenn have negative intervals. These are
exploratory signals, with multiple comparisons and strong regularisation.
Inspired Ultimatum also has 58.8% Played WR on 204 observations, illustrating
why played-only outcomes and model estimates can disagree.

The experimental pilot models copy effects and selection cards in
throughput_pilot.py. Copy choices favour own creatures; planeswalker copy
choices for Spark Double, opposing copy targets and Sakashima's optional
return ability are not used by the pilot. The engine abstracts opponents and
priority. Existing tests cover selected paths, not all Magic interactions.

No isolated one-for-one confirmation is implied. Recommended next step is a
small set of paired single swaps for consequential candidates after reviewing
the table. No further games have been run.
