# Aragorn B4 pool requalification

This is a retrospective qualitative review, not a new simulation. The full
181-card main/testboard pool was assessed first using the integrated B4
sample. Restricted-run results were then considered separately for 95 cards.
The commander is outside the three-tag assessment.

| Origin | Strong | Uncertain | Weak |
|---|---:|---:|---:|
| Main | 77 | 22 | 0 |
| Testboard | 30 | 25 | 27 |

Weak testboard cards are marked OUT in the register, with reasons and evidence.
The new qualified_pool_b4.json contains 55 testboard candidates. The original
deck and original testboard remain unchanged. User overrides can reverse any
qualification. No individual swap has been approved.

The full and restricted cohorts are not pooled. Conditional WRs and rank sums
are descriptive, not causal effects. Restricted results are available only
where reviewed. The full review notes and restricted notes are authored
qualitative judgments. Some pilot mechanics are incomplete, especially opponent
searches and resource/activation tracking. These limits matter for individual
cards. More tests are not automatically recommended for all Uncertain cards.

Reproduce the report from the repository root with

```sh
python3 projects/aragorn/tests/render_pool_requalification.py --out /tmp/aragorn-b4-review
```

The published view is
https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-requalification/report.html
