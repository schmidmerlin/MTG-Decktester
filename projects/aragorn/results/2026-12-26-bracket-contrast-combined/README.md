# Aragorn · Combined Sample Extension

This explicitly requested Sample Extension combines the original 300 and 300 fresh games per bracket. B3 380/600 wins, B4 246/600 wins. No draws, limits or errors. The separate [fresh batch](../2026-12-26-bracket-contrast-extension/README.md) remains available.

[Investigation](ANALYSIS.md) includes selected replication comparisons and fresh-batch event counts. The HTML contains all 100 cards, sortable and colour-coded by signed standardized effect. CSV and JSON contain the full counts and intervals.

The pilot and opponent fingerprints match the original. To reproduce, use an isolated checkout of commit 138c5d9bb0ab5465e0d34444516f6800595f82fe and restore baseline_v06/Lab/run_report.py from commit a3edcfebff48. This reporting-only file was part of the original code fingerprint. Run PYTHONHASHSEED=0 python3 projects/aragorn/tests/run_extension.py --out /tmp/aragorn-new. This writes fresh game records and observer counts locally. The original run data can be regenerated using the historical contrast instructions. Concatenate original and fresh JSONL by bracket, then use tools/bracket_contrast.py with --b3-adapter projects/aragorn/tests/run_b3.py. The analysis script accepts the combined JSONL and the fresh diagnostic files. Raw logs are not checked in.
