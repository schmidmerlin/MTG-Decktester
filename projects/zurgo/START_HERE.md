# Zurgo · Work assignments

Start with [development and onboarding](../../docs/NEW_DECK_CHAT.md) and
[playstyle insights](INSIGHTS.md). The latest implementation work is on
`codex/zurgo-validation-20261229`. Inspect its current head and compare with
main before editing. Keep useful work and use a separate working branch.
This is a fresh review of the project, not a reset of the code.

## Auftrag 0 · Einarbeitung

Read AGENTS.md, docs/PRINCIPLES.md, docs/NEW_DECK_CHAT.md,
docs/WORKFLOW.md and docs/POOL_WORKFLOW.md. Inspect the existing Aragorn
adapter, shared engine, opponent profiles, Zurgo deck, policy, tests and
corrections on the working branch. Identify implemented, partial and missing
behaviour from code and executable tests. Preserve the submitted list.
Record the game path and remaining gaps briefly, then start Auftrag 1.

## Auftrag 1 · Playable integration

Use the existing Python engine. Trace the Aragorn game path, connect the
Zurgo adapter and exercise a small deterministic scenario. Then run a complete
game with a documented test fixture of supported cards against B3 and B4.
Exercise mana, casting, combat, blockers, opponent actions and game termination.
Keep the fixture separate from the submitted 99 plus commander. Do not skip
unsupported cards or claim full Zurgo readiness from a fixture.

Deliver the adapter, tests, commands and results. Record any remaining
limitations. Stop at this assignment's boundary. Full card implementation,
longer validation and N300 require the next assignment.
