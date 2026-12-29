# New deck project

Copy this directory to projects/<deck-id> and replace the empty inputs.
Read docs/NEW_DECK_CHAT.md and docs/DECK_SWITCH.md first.

- deck.txt holds the submitted commander, main, testboard and exclusions.
- card_registry.csv records every card and its provenance.
- reference_adapter.py connects the deck to the existing game loop. Implement prepare
  and task. Keep shared card mechanics in the engine and deck priorities here.
- pilot_validation.json records executable integration checks. Use the shared
  card registry and check_pool for all selected candidates.
- tests/ contains deck-specific rule and integration tests.
- Add corrections.md when a problem is discovered. Store results in a new
  results/<run-id>/ directory only after an authorised run.

The shell cannot play until its adapter is implemented. See the Aragorn
reference adapter for the interface and its documented limitations.

## Reference check

From the repository root, plan or explicitly execute a small unchanged-deck
diagnostic after implementing the adapter

    python3 tools/deck_project.py --deck <deck-id> --bracket B3 --seed-start 900000
    python3 tools/deck_project.py --deck <deck-id> --bracket B3 --seed-start 900000 --games 1 --execute --out <new-directory>

The runner reads projects/<deck-id>/reference_adapter.py. Its prepare(root,
zones) must verify the deck, rules and actual game path and return a JSON-safe
object with ready=true only when checks pass. task(job) uses the existing
engine and returns an outcome. The diagnostic writes raw results and a
fingerprint. Full swap testing, card coverage and HTML reports still follow
the existing workflow. Use the shared pool checks before adding candidates.
