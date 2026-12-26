# Aragorn · Focused bracket comparison

This presentation reuses the B3/B4 colour-aware 500-attempt cohort. No games
were rerun and no deck changes were made.

- [Focused report](report.html)
- [Source data and original report](../2026-12-26-bracket-contrast-colour-500/README.md)

Drawn and T4 are the primary views. Played is optional. Each view shows
all cards in one sortable list. The signed difference is B3 standardized
effect minus B4 standardized effect. An optional filter selects direction.
Select a card to see its underlying WR, N and standardized effects.

B3 and B4 rank sums are computed independently from Drawn, Played and T4
WR ranks, with a minimum of 20 observations per metric. Lower is better.
Missing ranks leave the sum blank. The source report's contrast rank sum
remains available in the source data.

From the repository root:

```sh
python3 tools/bracket_contrast_views.py \
  --summary projects/aragorn/results/2026-12-26-bracket-contrast-colour-500/summary.json \
  --out /tmp/aragorn-focused.html \
  --source-url https://github.com/schmidmerlin/MTG-Decktester/tree/main/projects/aragorn/results/2026-12-26-bracket-contrast-colour-500
```
