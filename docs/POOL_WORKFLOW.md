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

## Resolve blocked verification

A failed pool preflight is a work list, not a reason to stop development.
The statistical simulation gate does not apply to implementing cards or
running focused deterministic tests through the actual deck game path.

For each missing card

1. Inspect the Oracle text and existing implementations. Identify the
   missing ability, pilot choice or executable test.
2. Implement the required behaviour within the authorised scope. For Zurgo,
   keep the shared engine and B3/B4 opponents unchanged and use the deck
   project and existing interfaces.
3. Construct a deterministic game state and invoke the same casting,
   activation, combat or trigger path used in play. Assert costs, legal
   targets, state changes and resulting events. Cover relevant negative
   cases and pilot choices. A metadata entry, generic cast test or
   isolated helper alone is insufficient.
4. Run these tests directly with unittest, without first requiring
   check_pool to pass. Fix failures and repeat. Small targeted diagnostic
   scenarios are permitted for verification within the assignment.
5. Register the passing test identifiers and actual implementation paths.
   Run check_pool again for the requested pool. Continue with the next
   missing card until the pool passes or a concrete technical limitation
   is documented with attempted fixes.

When preflight fails, distinguish missing registration, missing
implementation and failing tests. Never mark a card ready by adding
placeholder tests or skipping failures. Statistical swap runs remain
blocked for unverified cards. Once preflight passes, continue the
authorised test workflow without asking for a routine approval.

## Autonomous test development

The assigned development chat must design, write and run the focused
tests needed to verify each card. Existing tests may be reused when
they actually exercise the relevant behaviour. Do not ask the user to
write tests, specify test cases or approve routine test execution.
Run positive and relevant negative cases, inspect failures, correct the
implementation or test as appropriate and rerun. Register only passing
executable tests. Continue through the requested pool and rerun preflight.
If a real blocker remains, report the exact failure and attempted fixes.

## Autonomous card approval

The development chat may approve a card for the selected pool without
separate user approval once its implementation is connected to the actual
game path, relevant deterministic tests pass and the test identifiers are
registered. Run the pool preflight to confirm the complete selected pool.
If it fails, diagnose, fix and rerun within the authorised scope.
Approval is based on executable evidence, never on metadata alone.
Statistical simulations still require the user's task authorisation.
