# Aragorn · B4 card inspection

This view reuses the B4 reference and five-card exploratory swap games from
[the latest exploratory run](../2026-12-26-exploratory-get-lost/README.md).
It is a pooled view of that cohort, not a new unchanged-deck test.
Select any card to inspect its metrics, Wilson intervals, first-access
sources and recorded draw ordinals. Scryfall images load on inspection.

```sh
python3 tools/single_bracket_view.py --run projects/aragorn/results/2026-12-26-exploratory-get-lost --bracket B4 --out /tmp/b4.html
```
