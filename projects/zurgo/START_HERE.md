# Zurgo · Fresh Work start

Use the current main branch as the starting point for your understanding.
Work on a new branch. The earlier Zurgo implementation is preserved on
`codex/zurgo-validation-20261229`. Leave that branch untouched and do not
read or import its implementation during assignments 0 and 1. It will be
reviewed for useful components in a later assignment.

## Auftrag 0 · Einarbeitung

1. Read AGENTS.md, docs/PRINCIPLES.md, docs/NEW_DECK_CHAT.md,
   docs/WORKFLOW.md and docs/POOL_WORKFLOW.md.
2. Inspect the existing Python game loop, shared rules, B3/B4 opponent
   profiles and projects/aragorn/reference_adapter.py. Trace the path from
   deck input to game outcome.
3. Read the submitted projects/zurgo/deck.txt, cards.json and INSIGHTS.md
   for the deck and its intended playstyle. Defer the previous Zurgo
   driver, policy, helpers and test results until the later review.
4. Record a short account of the interfaces, reusable mechanics and gaps.
   Continue directly to Auftrag 1.

## Auftrag 1 · Playable test path

1. Create a Zurgo adapter on your new branch using the existing Python
   engine. Start with a deterministic scenario exercising real mana payment
   and casting. Extend the same path to combat and opponent interaction.
2. Use a documented, separate test fixture containing only supported cards.
   Preserve the submitted Zurgo list. Record the fixture and its limits.
3. Run one complete game against B3 and one against B4. Verify casting,
   combat, blockers, opponent actions and termination through the actual
   game path. Fix failures and repeat the affected checks.
4. Deliver the code, focused tests, commands, outcomes and remaining gaps.
   A fixture is not proof that the submitted deck is fully supported.

Stop at the verified boundary of Auftrag 1. Do not run N300 or change the
submitted list. Report any genuine blocker with the error and attempted
recovery. Do not switch to Forge.

## Later assignment · Review previous Zurgo work

After Auftrag 1 has been reviewed and the next assignment authorised, inspect
`codex/zurgo-validation-20261229` and its tests. Compare each useful component
with the new game path and current card text. Reuse validated behaviour where
appropriate, adapt it to the shared engine and test it in context. Avoid a
blind merge or duplicate rule implementations. The later card assignment
covers the full submitted list and pilot decisions before diagnostics and
authorised main tests.
