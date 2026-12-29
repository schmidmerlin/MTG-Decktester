# Zurgo B4 expanded individual swaps

## Design

The previous B4 selection was combined with the top 20 B3 sideboard cards
and bottom 20 B3 maindeck cards. B3 incoming rank uses equal ranks of
presence Δ and Drawn WR from the B3 presence study. B3 outgoing rank
uses pooled Drawn WR of the two unchanged-deck B3 runs, with T4 as
tiebreaker. Cards already in the B4 selection were added only once.
Game Changers were excluded using the repository's 2026-12-27 snapshot.
No replacement was backfilled after exclusion.

The resulting pool has 24 incoming cards and 29 outgoing slots. All
696 one-for-one replacements were rerun with 300 attempts each and a
shared 300-attempt original-deck reference. Seeds and seats are matched.
The pilot uses the named blue-counter and supported Gravecrawler-loop
fixes. The submitted deck was not changed. Lands and commander remain
fixed. The B3 evidence used for selection predates those pilot fixes.

## Results

The reference won 68 of 296 valid games (22.97%). Across 209,100 attempts
including the reference, 206,440 games were valid. There were 2,027 round
limits and 633 technical limits from the 300-permanent board cap.
Individual comparisons have 293–296 valid pairs. Exclusions are pairwise.

Venerated Stormsinger had the highest mean deck WR across the 29 slots,
23.49% (mean paired Δ +0.48 pp). Karlach was next at 23.01% (+0.06 pp).
The largest individual paired gains were +1.69 pp, shared by several
swaps including Gravecrawler for Martyr's Cause, Venerated Stormsinger
for Rising of the Day, and Ragavan for Grand Crescendo.

Removing Martyr's Cause gave the largest average paired improvement
across the 24 incoming cards (+0.89 pp). Talisman of Conviction (+0.56 pp)
and Skullclamp (+0.45 pp) followed. No individual comparison passed Holm
correction across 696 tests; the smallest adjusted p-value was 1.00.
These are leads for confirmation, not established improvements.

## Evidence

- `swaps.csv` contains all 696 paired comparisons and discordant counts.
- `incoming.csv` and `outgoing.csv` pool results across the opposite
  group. Card access metrics for outgoing cards use the reference.
- `outcomes.json` encodes outcomes by seed index. W/L/D are valid,
  R is a round limit and T a technical limit. Seed = 4400000000 + index;
  seat = index modulo 4.
- `run.json` records selection, source hashes and settings.
  `variant_hashes.json` identifies each tested deck.
- Reproduce with `python -m projects.zurgo.run_b4_expanded_grid --out <new-dir>`,
  then `python -m tools.report_zurgo_b4_expanded <run-dir> <unused> <new-report-dir>`.

Paired 95% intervals are approximate and unadjusted. The exact paired
tests are Holm-adjusted over all comparisons. Shared seeds, selection
and the abstract opponent model limit interpretation. The combo pilot
has a bounded loop budget and incomplete opponent responses.
