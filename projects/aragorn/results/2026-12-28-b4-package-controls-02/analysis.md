> Correction — A2 and D1 did not cast Reconnaissance due to its negative priority. See [the corrected retest](../2026-12-28-b4-recon-review-02/analysis.md).

# Aragorn B4 — package controls

600 paired seed indices per configuration, 12 configurations, 7,200 scheduled
games. The original deck is R0. The commander remains separate. Win rate is
wins divided by completed wins, losses and draws. No draws were recorded.
Technical limits are excluded, not counted as losses. The 98-card libraries
are diagnostic. Synthetic creatures use original cost, colours and type line,
no abilities, and power/toughness equal to mana value. This includes loss of
nonmana abilities where applicable. These are not legal deck lists.

## Findings

- Removing Alarm alone did not show a clear effect: original minus removed
  −0.33 pp, paired 95% interval −4.48 to +3.81. Its contribution remains uncertain.
- The original beats the generic-dork reference by 4.17 pp (1.14 to 7.21).
  This includes all differences in abilities and stats, not only mana.
- Keeping shared enablers with scaling dorks beats replacing those enablers
  by 3.68 pp (1.38 to 5.98). With generic dorks and Alarm absent, shared
  enablers improve the result by 5.68 pp (3.14 to 8.21).
- With shared enablers replaced, retaining scaling dorks improves on
  cheap-only by 2.34 pp (0.17 to 4.51). The original vs cheap-only comparison
  also changes shared enablers.
- The Alarm-by-inherent-dork interaction was +0.33 pp (−3.97 to +4.64).
  The data cannot resolve a modest interaction or attribute Alarm value to
  nonmana untaps. The previously observed association is not a measured
  causal benefit.
- Reconnaissance replacing Alarm won 21.50%; replacing Arcane Denial while
  retaining Alarm won 22.67%. These are different slot decisions.
  Neither demonstrates an improvement over the original.
- Thalia's diagnostic retained the body. Both taxes on versus neither was
  +0.17 pp (−0.82 to +1.15). This does not measure replacing Thalia.
  Enemy responses and opportunities are abstracted by the opponent model.

## Design and limitations

All configurations use the same 600 seed indices, seat schedule and weighted
opponent profiles. Different deck sizes and random consumption can change
shuffle positions and later decisions. Paired intervals use only valid pairs
or complete sets for each contrast, with normal approximations and no
multiple-comparison correction. Results are conditional on this heuristic
pilot and opponent model. The experiment did not record individual Alarm
untaps or postcombat mana spending, so it cannot establish why Alarm works.
The test of generic creatures also changes combat stats and removes ancillary
abilities. The original list was not edited.

The runner permits 98-card diagnostic libraries in two legacy engine length
assertions. Board-budget and timeout limits are logged as limits. The first
attempt was interrupted on a board budget exception and is not part of this
cohort. The completed run uses the corrected limit handling.

Run `python projects/aragorn/tests/run_package_controls.py --out <new-dir>
--games 600 --workers 8 --execute` from the repository root. Summarise with
`python projects/aragorn/tests/report_package_controls.py <new-dir>`.
See run.json for exact substitutions and summary.json for paired contrasts.
