> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

# Review Swaps

Review Swaps is the post-test review command. It combines the history, the
retest, the qualification decision and the proposed changes in one report.
Swap Signal Review is a decision check within this command.

## Workflow

1. Record the deck version, active pools, tags and overrides immediately
   before the retest. Compare with the previous full-pool qualification.
2. Reuse the authorised retest or run it only when authorised. Record the
   bracket, engine, opponents, seats, seeds, constraints and outcomes.
   Include all tested swap sets and their deck hashes. Simultaneous swaps are
   sets, not individually proven pairs.
3. Review the full-pool and retest evidence separately. Compare Drawn, Played
   and T4 with their Ns, rank sums, roles and actual pilot coverage. Form card
   expectations from the deck and card text before interpreting the results.
4. Before redoing Uncertain cards, ask the user for the **Signal Draw WR
   reference card** and the review mode. Show the reference card's Drawn WR,
   N and cohort. Use an actual measured card in the same bracket and cohort.
   Do not choose a reference silently. If the card has no Drawn observations,
   request another reference.
5. Split Uncertain cards from both the mainboard and swapboard above, below
   and equal to the reference. Keep missing values separate. This is a
   screening split. Qualify with all three metrics, sample sizes, role and
   alternatives. Above can support Strong and below can support Weak.
   Equal, missing or conflicting evidence can remain Uncertain. Do not
   automatically exclude a mainboard card or change a deck list.
6. Apply the **Top 50 Drawn WR Override** when requested or enabled for the
   review. Rank mainboard and swapboard together in the same compatible
   cohort, excluding the commander and cards with fewer than 100 Drawn
   observations. Rank by exact wins/N, then higher N, then card name.
   Mark the top 50 Strong, including previously Weak cards, unless an
   explicit user override takes precedence. Leave all other tags unchanged.
   Record the rank, N, prior tag, final tag and source. This is a screening
   rule and does not prove causal impact or authorise deck changes.
7. Use the selected review mode below. Preserve prior observations and tags.
   Ask for confirmation only for a few strategically important borderline
   cards with at least one supportive metric. Respect existing user overrides.
8. Record the new tags and reasons. Keep proposed, approved and rejected
   replacements separate. Update the active swapboard manifest and register.
   Preserve OUT cards with reasons and evidence. No deck change without
   approval.
9. Publish the complete shared HTML report and verify GitHub Pages. Include
   pre/post tags, retest outcomes, tested swap sets, split and reference,
   qualitative review, pending decisions and approved changes. Offer relevant
   next steps from SWAP_TESTS.md without starting another run.

## Review modes

### Review without new samples

Reclassify Uncertain cards from both pools using existing compatible results.
Keep cohorts separate and explain remaining uncertainty. No simulation runs.

### Review with a new sample for the middle

First perform the same review using existing data. Only cards still Uncertain
form the middle group for a new targeted sample. Record which cards can move,
the chosen swap design, reference, N targets and game budget before the run.
Use the documented swap limits and implementation preflight. If a reference
can be measured in the same new cohort, do so. Otherwise label its original
cohort and keep comparisons separate. Do not automatically rerun Strong or
Weak cards. Reclassify the middle group after the sample and report remaining
uncertainty. A new design is a new cohort. Sample Extension is reserved for
an explicitly requested extension under identical conditions.

## Scope and safeguards

The Top 50 override applies only when enabled for the review. The cutoff
can split equal WRs using the documented tie-break. Do not rank using a
different cohort for cards absent from the retest. Keep their prior tags.
A user may override any tag after the ranking.

The default reference split applies to Uncertain cards only. Strong cards can
be checked for mixed signals with Swap Signal Review. High observed win rates
in a well-sampled metric can support Strong even for situational cards. A high
conditional rate does not prove causal impact or statistical significance.

The Aragorn B4 reference of 31.0% was a specific earlier user choice.
Never reuse it automatically for another deck or run. Mainboard and swapboard
tags are separate from approval to change the deck.

## Required outputs

- Combined sortable card table with current tags, metrics, N and reasons.
- Pre-retest to final tag history and user overrides, with cohort provenance.
- When enabled, the Top 50 Drawn WR ranking and all changed tags, including
  ties and any user override that takes precedence.
- Retest configuration, outcomes and all tested swap sets.
- Reference card, split, qualitative exceptions and open confirmations.
- Proposed, approved and rejected deck changes. Explicitly state when none
  exist. Explain how the active pool changed.

## Workflow economy

Use one qualification pass with the reference split and signal checks.
A cutoff and a signal review are decision aids within that pass, not mandatory
separate runs. Repeated Exploratory Swaps is a choice of pool and sampling
parameters. Keep Sample Extension, Stress Test, Bracket Contrast and controlled
individual swaps available for distinct questions. Do not run them by default.

## Storage and outputs

Keep machine-readable run configuration, selections and measurements in the
repository for reproducibility and subsequent analysis. The HTML embeds the
inspector data and is the primary user view. It does not fetch CSV or JSON
files to update itself. CSV exports support spreadsheet analysis and Python
readers. JSON supports run configuration, selection, metrics, overrides and
report generation. Keep public downloads only where useful or linked. Do not
remove files consumed by scripts or break existing report links.

## Current implementation check

The Aragorn B4 review script reproduces a named historical snapshot.
The existing constrained runner reads its historical decisions.json and the
block runner uses its configured full pool. The qualified_pool_b4.json file
is not automatically consumed by those runners. Before any new middle-group
sample, connect the selected current pool explicitly and verify the planned
selection. Do not silently rerun an older pool.

The qualitative assessment of the B4 workflow and output usage is in
[the Aragorn review](../projects/aragorn/reviews/b4_workflow_assessment.md).
