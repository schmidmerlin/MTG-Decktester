# Zurgo B4 five-swap combinations

All 32 subsets, including the unchanged reference, used the current Python
pilot. An initial 500 seeds plus 20 additional seeds were attempted per
configuration. The first 500 seeds valid in every configuration form the
paired cohort. Limits were excluded. All attempts remain encoded in run.json.

The five-swap list achieved 101/500 (20.2%) against 82/500 (16.4%) for
the reference, a paired increase of 3.8 percentage points. Its approximate
unadjusted 95% interval is +1.07 to +6.53 pp. The four-swap version without
Ragavan for Grand Crescendo achieved 99/500 (19.8%). Results were selected
from 31 comparisons and require independent confirmation.

Reproduce with the Python runner and tools/zurgo_b4_combo_extension.py.
The extension and report scripts use the documented temporary run directory.
The submitted deck was not changed.
