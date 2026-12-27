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
3. Retain Strong for convincingly high observed performance in any well-sampled
   metric, even for situational cards. A high conditional WR is a screening
   signal, not proof of significance or a causal effect. Do not automatically
   reward a tiny Played sample or ignore contradictory evidence.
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

## Complete post-test sequence

1. Finish and validate the authorised run. Report only its compatible cohort,
   with all cards, Drawn/Played/T4, N and rank sum. Keep previous runs separate.
2. Requalify the full pool from deck roles and measurements, then inspect the
   restricted run separately where available. Use only Strong, Uncertain and
   Weak. Store reasons and user overrides separately from measured values.
3. Apply a Drawn cutoff only when explicitly requested. Record the reference
   card, exact WR, strict comparison and scope. Default to the swapboard.
   Do not apply the Aragorn 31.0% cutoff to other decks or runs. Suggest
   justified exceptions for confirmation. A mainboard tag does not authorise
   removing a card from the deck.
4. Run Swap Signal Review on the Strong swapboard cards. Keep well-sampled
   high signals Strong, move clear mixed cases to Uncertain, and ask only about
   strategically important borderline cards with at least one supportive metric.
5. Apply confirmed overrides, retain other pending cards' existing tags, and
   update the active manifest and register. Keep OUT cards and reasons visible.
6. Publish the complete report using the shared HTML shell and GitHub Pages
   workflow. Include cohort provenance, all metrics and N, reasons, changes and
   pending confirmations. Verify the Pages deployment. Offer the next steps
   from SWAP_TESTS.md. No new simulation or deck swap starts automatically.

The B4 cutoff and individual decisions are recorded in the Aragorn project.
The cutoff is optional and does not replace qualitative qualification.

The user can override any tag. An explicit override takes precedence over
the suggested qualification and must retain its source and previous tag.
For the complete retest and swap history use [Review Swaps](REVIEW_SWAPS.md).

For new reviews, use the unified [Review Swaps](REVIEW_SWAPS.md) sequence.
Its user-selected Drawn reference and review mode precede the reassessment
of Uncertain cards in both pools. Signal Review remains a check for
strategically important mixed signals.

## Top 50 Drawn WR review signal

Use the Top 50 ranking in [Review Swaps](REVIEW_SWAPS.md) to flag cards
for reconsideration before recommending Weak. A top-50 card can remain
Uncertain or be judged Strong after review. The ranking never automatically
sets Strong. Keep explicit user overrides separate and record reasons.
Earlier B4 Top 50 override outputs remain historical records.
