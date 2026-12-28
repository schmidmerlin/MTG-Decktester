# Rotating vs fixed exploratory sampling

Rotating: 5,552 attempts, 5,546 valid games, 985 wins, 4,561 losses and 6 limits. All 82 testboard cards reached Drawn N ≥ 100 and T4 N ≥ 40. The fixed reference used 24,000 attempts. At a matched budget, 42 of 82 testboard cards met both targets.

Across 30 balanced fixed subsamples, median testboard Spearman agreement with a disjoint fixed holdout was 0.300 vs 0.264 for Drawn, 0.672 vs 0.659 for Played, 0.296 vs 0.227 for T4, and 0.399 vs 0.411 for rank sum (rotating vs fixed). These are agreement measures with a noisy reference, not proof of accuracy. Fixed subsamples overlap across repeats and the rotating sample is unchanged.

The rotating sampler covered testboard cards efficiently but did not balance mainboard removals. 22 of 99 mainboard cards were never removed. Use this run for exploration, not for reliable individual cut or replacement decisions. A later constrained test can address missing removal exposure. The cohorts remain separate and no deck changes have been approved.

[Previous fixed report](https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-expanded-exploratory/report.html)
