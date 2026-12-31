# Commander testing workflow

This is the central decision sequence for every deck. Select the deck and
bracket explicitly. The deck list, candidate pool and user overrides are
versioned inputs. No step starts a new simulation or changes a deck implicitly.

## 1. Explore

Use a broad legal candidate pool and random multi-card swaps. The default
exploration uses adaptive blocks with a mean threshold of two natural draws
per incoming card. Restore the original deck after each block, prioritise
undercovered cards randomly, and stop at 100 Drawn / 40 T4 per card or the
game budget. Selection never uses wins or losses. Record selection,
seeds, deck hashes, engine and opponent versions, outcomes and coverage.
Keep Commander separate and preserve deck legality. Apply land protection only
when selected for the experiment. Validate every card in the selected pool in
the active pilot before running. Report Drawn, Played and T4 with N, overall
win rate and rank sum for all cards. Keep incompatible cohorts separate.
Use the existing selection and reporting tools where possible.

## 2. Review

Choose a review without new samples by default. For a requested signal split,
ask for the Signal Draw WR reference card and show its measured WR, N and
cohort before reassessing Uncertain cards in both pools. Keep missing and equal
values separate. Reassess roles, alternatives, pilot coverage and all three
metrics together. Strong, Uncertain and Weak are judgments, not causal effects.
Use a single qualification pass. Check strategically important mixed signals
within it. Use the Top 50 Drawn WR as a review signal within the same
compatible cohort. Do not recommend Weak for those cards on the strength of
the ranking alone. Reassess any proposed Weak rating, considering role,
other metrics and N. Strong and Uncertain both remain possible. Record
exceptions and the reasoning in [Review Swaps](REVIEW_SWAPS.md).

## 3. User Overrides

Ask about a small set of consequential borderline choices. Apply explicit user
choices after screening and retain the original judgment. The Top 50 signal
is a review suggestion, not a user override. A tag
change does not approve a deck change. Preserve excluded cards with reasons
and evidence in the registry.

## 4. Extend when useful

Use existing evidence first. If uncertainty can change a decision, select
only the relevant middle group for a new targeted sample. Record the design,
coverage target and budget before running. A Sample Extension adds new seeds
to an explicitly named compatible cohort under identical conditions. A
changed pool or design is a new cohort. Neither operation is automatic.

## Simulation budget

No scope creep. N > 300 per variant, including extensions and N1000
comparisons, requires a direct user command specifying the requested
scope. The autonomous total is at most 5,000 games per assignment across
all arms and stages. A large project may use at most 20,000 total only
with explicit user authorisation of the larger budget. See
[Swap Tests](SWAP_TESTS.md) for counting and stopping rules.

## 5. Test concrete swaps

First identify several promising IN and OUT candidates together using existing
compatible evidence and role coverage. Build a bounded matrix of legal
one-for-one replacements (normally 3–5 candidates per side when available).
Screen the matrix against a shared unchanged reference with matched seeds,
seats and opponents. Reuse reference games. Narrow to the decisions that
matter before confirming finalists. Follow the aggregate budget and stopping
rules in [Swap Tests](SWAP_TESTS.md). Multi-card exploration supplies
hypotheses, not proof of an individual replacement.

## 5b. Sequential Swaps (optional)

Use Sequential Swaps only when several already screened replacements may
interact. Freeze the shortlist, order, acceptance rule and total budget.
Carry accepted changes into the next test reference and leave rejected or
inconclusive swaps out. Record paired results and decisions. Validate the
final combination against the original on fresh paired seeds within the
budget. Avoid testing the full pool or all combinations at each step.
Keep the active deck unchanged until user approval.

## 6. Decide on deck changes

After every report, recommend the most useful standardized next workflow
steps for the observed result. Repeating full-pool exploration or Sequential
Swaps is appropriate when the reference or the evidence has changed. See
[Reporting](REPORTING.md) for the decision guidance. Present proposed changes
and evidence. Ask for approval when changing the
active list. If there are no proposed changes, finish with the review and
next-step recommendation. Never require a separate approval for routine
implementation or validation within an authorised test.

## Independent comparisons

[Bracket Contrast](BRACKET_CONTRAST.md) is the preferred optional comparison
for relative performance across brackets and situational cards. Use the same
deck and pilot, separate bracket cohorts and report sample sizes. A large
standardised difference is a signal for review. Targeted
[stress tests](STRESS_TESTS.md) remain available for a specific unresolved
mechanic or pressure question and are off by default.

## Implementation and outputs

[Swap Tests](SWAP_TESTS.md) retains selection and sampling details.
[Review Swaps](REVIEW_SWAPS.md) and [Swap Signal Review](SWAP_SIGNAL_REVIEW.md)
retain detailed review rules and historical context. They are not additional
mandatory stages. [Reporting](REPORTING.md) defines the full combined table,
HTML and machine-readable outputs. Keep source data needed by tools and
publish approved reports according to [GitHub Pages](GITHUB_PAGES.md).
[Deck Switch](DECK_SWITCH.md) defines deck onboarding. Shared card mechanics
belong in the engine, with deck choices supplied by the deck policy.

## Report publication

After each authorised test, follow [GitHub Pages](GITHUB_PAGES.md). Stage the
interactive report and its public dependencies, check the deployment, and
share the verified Pages URL in the chat and result summary. Working branches
do not deploy automatically. If the report is not on main or deployment
fails, provide the source link and state the publication status.

## Execution and provenance

The Aragorn adapter for the shared runner is
`projects/aragorn/tests/run_workflow.py`. It plans by default. Pass
`--execute --out <new-directory>` to run an authorised test. The currently supported adapter is Aragorn.

From the repository root, examples for planning only

```sh
python3 projects/aragorn/tests/run_workflow.py --mode explore --bracket B4 \
  --pool projects/aragorn/qualified_pool_b4.json --land-protected \
  --threshold 2 --batch 4 --max-games 5000 --seed-start 900000
python3 projects/aragorn/tests/run_workflow.py --mode contrast --bracket both \
  --games 300 --seed-start 900000
```

For individual swaps use `--mode swaps --pool <pool.json> --swaps-file
<swaps.json>`. The file contains an array of objects with one name each in
`removed` and `added` arrays. The unchanged baseline and each swap share
game indices. Adaptive exploration uses consecutive game indices and checks the mean draw
threshold after each batch. In-flight games can overshoot it. Fixed sampling
remains available with `--sampling fixed --variants N --games N`. Brackets
share indices for comparison.

The run manifest records content hashes for engine, card data, deck files,
policy, adapter and tools, plus settings, selection and seed schedule.
The model hash is deliberately conservative and may change after edits to
unused source files. The run hash additionally includes selection and seeds.
Do not merge runs with different model hashes. Legacy results have their
original provenance and cannot be resumed through the new runner. The
adapter currently supports the Aragorn pilot and its registered expanded
pool. Other decks need their own validated adapter. Existing historical
runners remain available for inspecting old procedures.

## Optional group hypothesis review

[Group Hypothesis Review](GROUP_HYPOTHESIS_REVIEW.md) is the preferred
method for investigating deck structure and group interactions. Define
groups and hypotheses before evaluation. Reuse existing compatible data
first. Collect strong theses, revisit contradicted assumptions and propose
targeted tests only when they can change a decision. No games or deck
changes start automatically.

Retired network discovery and earlier prototypes are in [the archive](../archive/README.md). They are not part of the active workflow.
