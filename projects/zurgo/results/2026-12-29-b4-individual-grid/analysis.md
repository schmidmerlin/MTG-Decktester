# Zurgo B4 · individual swap grid

## Design

Screened 50 sideboard candidates using 80 random six-card B4 variants,
40 attempts per variant, until each candidate had at least 300 valid
in-deck observations. Selected 20 incoming cards by equal rank sum of
presence Δ and recorded Drawn WR. This selection is exploratory and
sensitive to small Drawn samples. The 20 outgoing nonland cards were
selected by lowest pooled Drawn WR in the two historical unchanged-deck
B4 runs, with T4 as a tiebreaker. Land-capable slots and commander stayed
fixed. The submitted list was preserved.

Tested every incoming × outgoing combination separately against the original
deck, 400 single-card replacements. Each variant and the reference used
300 attempts with identical seed indices and seat rotation. The same
current Python pilot and B4 opponents were used throughout. The historical
B4 reports used an older pilot and are selection evidence only.

## Results

Reference: 60 wins in 297 valid games, 20.20%. Grid and reference:
120,300 attempts, 119,235 valid, 1,049 round limits and 16 technical
limits. Each swap has 295–300 valid paired games. Limits are excluded
pairwise. The screening had 3,172 valid games and 28 limits.

Highest incoming mean deck WR across the 20 slots were Blood Artist
(20.99%), Venerated Stormsinger (20.91%), Ragavan (20.73%) and Karlach
(20.72%). These are shared-seed averages, not independent samples.

Best observed individual swap was Ragavan for Ashnod's Altar, 70/297
versus 60/297, paired Δ +3.37 percentage points. Its unadjusted 95%
interval was +1.31 to +5.42 pp. No swap passed Holm correction across
400 comparisons (smallest adjusted p = 0.78125). The result is a lead for
confirmation, not a proven improvement.

Removing Ashnod's Altar had the largest average gain across the 20 tested
replacements (+1.45 pp), followed by Rising of the Day (+0.89 pp),
Viscera Seer (+0.83 pp) and Phyrexian Altar (+0.81 pp). This does not
justify removing the entire sacrifice package. The pilot supports some
Gravecrawler loops, with a bounded iteration budget and incomplete
opponent responses.

## Evidence and reproduction

- `swaps.csv`: all 400 comparisons, paired discordant counts, intervals and
  Holm-adjusted p-values.
- `incoming.csv`, `outgoing.csv`: averages across all 20 counterparts.
  Incoming access metrics pool the corresponding 20 variants. Outgoing
  access metrics come from the reference games.
- `outcomes.json`: one character per seed index, W/L/D for valid games,
  R for round limit and T for technical limit. Index i uses seed
  4300000000+i and seat i modulo 4.
- `run.json`, `screen_run.json`, `screen_summary.json` and
  `variant_hashes.json` record selection, settings and fingerprints.
- Run `python -m projects.zurgo.run_b4_individual_grid screen --out <new-dir>`
  then `python -m projects.zurgo.run_b4_individual_grid grid --screen <screen-dir> --out <new-dir>`.
  Build the report with `python -m tools.report_zurgo_b4_grid <grid-dir> <screen-dir> <new-report-dir>`.

Paired intervals are approximate and unadjusted. Exact discordant-pair
tests are Holm-adjusted over the 400 swaps. Shared seeds and selection
affect rankings. The abstract opponents and remaining pilot limitations
restrict conclusions. No deck changes were made.
