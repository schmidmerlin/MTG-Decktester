# Aragorn B4 workflow assessment

## What happened

The swapboard began with 21 Strong, 54 Uncertain and 7 Weak. The constrained
retest used four swaps per side across 610 blocks. It recorded 7,556 attempts,
7,547 valid games and 9 limits. The deck won 1,553 valid games. The sample
contains simultaneous swaps and does not establish individual replacement
effects.

Full requalification produced 30 Strong, 25 Uncertain and 27 Weak. The
31.0% Drawn cutoff reduced the active swapboard from 55 to 45. Signal review
and the Rhystic Study override left 26 Strong, 19 Uncertain and 37 Weak.
The active pool fell from 75 before the retest to 45. No individual deck
replacements were approved.

## Qualitative review

The full-pool reassessment and the signal check recovered useful distinctions
that a Drawn-only cutoff missed. The 31.0% reference was based on only
100 Drawn observations for Aragorn and Arwen. Close differences should not
be treated as reliable rankings. The initial cutoff also changed 12 mainboard
tags outside the intended scope. They were restored.

The workflow had too many successive classification passes. A single review
can use the user-selected Drawn reference as an initial split, then assess
Drawn, Played, T4, role and sample size together. High-performing situational
cards may deserve Strong. Ask only about a few important borderline cards.

A new middle-group sample is useful when plausible results could change a
decision. It costs games and can still leave small differences unresolved.
Use existing data first when further sampling is unlikely to change the
decision. Never combine incompatible runs or select only favourable games.

## Output and implementation audit

The HTML contains the inspector JSON and renders without fetching CSV or JSON
files. Card images are fetched on demand. The renderer reads cards.csv,
summary.json, sources.csv and composition.csv. The source selection, run
configuration and game logs support reproducibility and later analysis.
The review history, tested-swaps CSV and empty deck-decision CSV are useful
exports, but their contents are also shown or summarised in the HTML.

The current Review Swaps script is an Aragorn B4 snapshot. The existing
run_constrained_uncertain.py still reads the historical uncertain-review
decisions, not qualified_pool_b4.json. The block runner uses its configured
full pool. The qualified manifest is not yet a universal automatic runner
input. Before a new targeted sample, verify that its runner actually consumes
the selected current pool. Avoid silently reusing the historical selection.
