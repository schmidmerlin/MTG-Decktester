# Pool validation

Development order is in [NEW_DECK_CHAT.md](NEW_DECK_CHAT.md). Apply this
preflight to the selected pool before any authorised simulation.

1. Resolve card identities, legality and the requested pool.
2. Reuse or implement the actual rules and pilot decisions. Test costs,
   timing, targets, triggers and outcomes, including negative cases.
3. Register executable checks in tools/card_rules_registry.json for shared
   rules and projects/<deck>/pilot_validation.json for deck integration.
   Entries contain repository-relative rules paths and test identifiers
   of the form path/to/test_file.py::ClassName.test_method.
4. Run tools.pool_readiness.check_pool with the complete selected pool and
   applicable registries. Missing tests, skipped tests or failures block
   simulation. Fix the gap and repeat within the authorised task.
5. Run only the requested simulation after preflight. Record the model,
   configuration and results under [WORKFLOW.md](WORKFLOW.md).

An inventory or metadata entry alone does not validate a card.

## Scope for Zurgo

Use existing engine interfaces and opponent profiles unchanged. Implement
new cards in the deck project and test their actual use. Refine the own-deck
pilot after observing play. Record limitations without expanding the engine
or opponents.
