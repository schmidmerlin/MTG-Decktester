# Branch cleanup validation – 2027-01-01

All 18 remaining topic branches were compared against main. Their heads and open pull requests were checked. No open pull requests were found at review time.

## Ready for manual deletion

- `codex/zurgo-full-integration-20261229`
- `codex/zurgo-integration`
- `codex/zurgo-land-sequential-20261231`
- `codex/zurgo-n300-20261229`
- `codex/zurgo-n300-reports-20261229`
- `codex/zurgo-pilot-review-20261229`
- `codex/zurgo-plausibility-review-20261229`
- `codex/zurgo-playable-path`
- `codex/zurgo-retest-20261229`
- `codex/zurgo-rules-audit-20261229`
- `codex/zurgo-rules-release-20261229`
- `codex/zurgo-scope-alignment-20261229`
- `codex/zurgo-validated-plausibility-20261229`
- `codex/zurgo-validation-20261229`
- `codex/zurgo-validation-review-20261229`
- `docs/aragorn-reset-inventory-20261230`
- `docs/jetmir-aragorn-comparison-20261230`
- `docs/zurgo-play-plausibility-20261229`

The differing files from each branch's changes since its merge base are preserved as content-addressed blobs on main. [Manifest](../archive/branch-cleanup-2027-01-01/manifest.json) maps original paths, blob hashes, branch tips and main hashes. These snapshots preserve file contents, including older code, but do not preserve every historical commit. The original Git commit history may become unavailable after deletion and garbage collection.

## Reconciliation

The Aragorn reset inventory and Jetmir comparison were copied to their original documentation paths as dated historical records. Zurgo land-sequential results were copied to their original result directory. They do not change the current deck or approve new swaps. The older Zurgo implementations and scripts are archived for reference, without replacing newer main code or activating historical test budgets.

Two focused Aragorn base-engine fixture tests passed against current main code and card data. The Jetmir fixture now supplies its own minimal card data. These tests do not validate a complete Jetmir deck.

No branch was deleted by this operation. Check that the branch tip still matches the manifest before deleting it. Keep main.
