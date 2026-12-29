> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

# Swap Signal Review

Suggested command name `Swap Signal Review`. Use it after a qualification or
when a user requests a second look at Strong swapboard cards. The default scope
is the active swapboard. Mainboard tags and deck lists stay unchanged unless
explicitly included.

## Procedure

1. Record the current pool and tags. Select Strong swapboard cards. Use the
   latest relevant cohort for each card. If a card was absent from that cohort,
   use its last compatible full-pool cohort and label the source. Never pool
   incompatible samples.
2. Compare Drawn, Played and T4 WR with their own sample sizes and distributions
   in the same bracket and cohort. Consider the card's role and actual pilot
   coverage. A missing metric is not a zero.
3. Consider a well-sampled high metric as a signal for review, including
   situational cards. Assess all metrics, role and alternatives together.
   A conditional WR does not establish a causal effect.
4. Move clearly mixed Strong cards to Uncertain when the available metrics
   disagree and role does not resolve the disagreement. Do not assign Weak
   automatically. Preserve exactly Strong, Uncertain and Weak.
5. Request confirmation before changing a small number of high-risk cards.
   These are cards with a credible important deck role and at least one
   supportive metric where an automatic downgrade could discard a valuable
   option. List the card, metrics, risk and proposed tag. Keep the current tag
   until the user chooses. Do not request confirmation for every card.
6. Save the previous and new tags, reasons, cohort, metrics, and decisions.
   Update the active pool and register without deleting historical cards.
   Do not swap the deck or simulate automatically.

Quartiles and N floors can help screen a cohort, but are provisional. They
must not become universal significance thresholds. Compare metric-specific
distributions and inspect sample size, selection, and role before deciding.

## Automation risks

- Drawn, Played and T4 overlap. Played selects situations where a card was used.
- Small samples and many comparisons can create apparently exceptional rates.
- Late finishers, lands, free mana and protection can be poorly represented by
  one metric. Incomplete pilot behaviour can hide their contribution.
- Multiple simultaneous swaps and adaptive selection confound card effects.
- A card absent from the restricted run cannot be compared as if it had been
  retested. Keep cohort provenance visible.
- Repeated cutoffs can shrink the pool too far. Track transitions and retain
  all excluded cards with reasons and evidence.
- Mainboard and swapboard are different decisions. A tag change does not
  authorise a deck replacement.

## Relationship to Review Swaps

For a complete post-test review use [Review Swaps](REVIEW_SWAPS.md).
This document describes the signal check for mixed results. It does not
require a separate pass, new simulation or automatic tag change.

## Top 50 Drawn WR review signal

Use the Top 50 ranking in [Review Swaps](REVIEW_SWAPS.md) to flag cards
for reconsideration before recommending Weak. A top-50 card can remain
Uncertain or be judged Strong after review. The ranking never automatically
sets Strong. Keep explicit user overrides separate and record reasons.
Earlier B4 Top 50 override outputs remain historical records.
