# Starting a deck in a new chat

Read AGENTS.md, docs/PRINCIPLES.md, docs/WORKFLOW.md,
docs/DECK_SWITCH.md, docs/POOL_WORKFLOW.md and docs/REPORTING.md first.
Read docs/SWAP_TESTS.md when testing swaps. Work from the current repository
and inspect the actual code before proposing changes.

## What already exists

This is a Python Commander simulation prototype. The shared mechanics and
legacy game engine are under baseline_v06/engine; baseline_v06/Lab contains
opponent models and related logic. tools/ contains shared validation,
fingerprints, sampling, execution and reporting helpers. The active Aragorn
adapter, policies, tests and data live under projects/aragorn. The common
workflow entry point there still uses Aragorn-specific code. Do not assume a
new deck is already supported by that entry point.

Reuse the game state, mana, combat, opponent profiles, reporting and execution
machinery where applicable. Extend shared mechanics when a new deck exposes
a gap. Keep deck priorities and integration tests in projects/<deck>. Aragorn
is a reference for integration, not a source of universal pilot priorities.
Historical results remain tied to their original model and inputs.

## Copyable shell and reference

Copy templates/deck_project/ to projects/<deck-id> and fill it from the
submitted deck. The shell is deliberately empty and refuses execution.
projects/aragorn/reference_adapter.py demonstrates the contract using the
existing Aragorn pilot. Read its limitations before reusing the pattern.
tools/deck_project.py provides a small unchanged-deck diagnostic with a
fingerprint and raw output. It does not replace the swap workflow or the
complete HTML report. A new deck must implement and validate its own adapter.
Kastral has historical results but no integrated pilot in this repository.

## Card research and implementation are part of the assignment

An authorised deck test includes checking every selected card against its
current Oracle text and the actual pilot. Use the saved card data first and
consult official rulings when timing or interactions are unclear. Review all
faces, costs, targets, conditions, triggers and effects. Reuse existing rules
only after checking that they cover this card's behaviour.

Implement missing behaviour in the shared engine where reusable. Add
deck-specific play priorities in the deck project, including when to cast,
activate, hold or use a card. Connect each rule to the game path and test
positive and negative situations there. Record the implementation and
executable test references in the existing validation registry. Track
unsupported cards explicitly and continue implementing them within scope.
An inventory or a passing isolated helper does not complete a card.

## Order of work

1. **Read the assignment and inspect the baseline.** Identify the requested
   deck, bracket, test design, budget and deliverables. Check the current
   branch, existing changes and relevant instructions. Preserve other chats'
   files and branches. Ask only about consequential missing decisions.
2. **Prepare the deck.** Record commander, main, testboard and exclusions in
   deck.txt and card_registry.csv. Check size, identity, duplicates, card
   faces and current card text. Review each selected card as described above.\n   Keep the submitted list unchanged unless
   explicitly authorised.
3. **Trace and connect a small game path.** Trace the Aragorn adapter to
   the existing game loop and identify the integration points. Immediately
   connect a narrow, deterministic scenario for the new deck through its
   adapter. Exercise real state changes such as mana payment and casting.
   Test the path before building further standalone components. Do not
   switch to Forge or another engine without an explicit user instruction.
4. **Extend the same path incrementally.** Add missing shared mechanics and
   deck-specific priorities as each scenario requires them. Connect each new
   component to the game loop and test its effects there. Keep reusable rules
   in the engine and deck decisions in projects/<deck>. Replan after relevant
   state changes. Record corrections and positive and negative tests.
5. **Complete and verify the integration.** Check the actual adapter against
   the entire selected deck and both requested profiles. Register executable
   card checks and verify preflight rejects unsupported behaviour. Run
   focused integration and shared regression tests. Do not silently fall back
   to Aragorn or skip cards. A passing isolated test is insufficient.
6. **Run diagnostics, then the authorised validation.** Use small games to
   inspect decisions and outcomes, then a longer validation when requested.
   If the assignment specifies ten games, a longer check and N300 per bracket,
   inspect each stage before proceeding. Keep model settings fixed within a
   run. Respect the authorised game budget and stop for material rule errors.
7. **Execute and report the requested test.** Use the existing workflow and
   reporting tools, preserve seeds and model fingerprints, and separate
   incompatible cohorts. Report actual wins, losses, limits and errors.
   Include all cards and the required metrics, with sample sizes and missing
   values. Follow docs/GITHUB_PAGES.md for authorised reports. Do not change
   the active deck or start optimisation without instruction.

## Progress and escalation

Continue through the authorised steps without asking for approval for routine
implementation or validation. A plan, a commit containing scaffolding, a
passing isolated test or a promise is not completion. When reporting progress,
state what now works, the command and result, what remains, and the next action.
Mark an intermediate step as intermediate. If a genuine blocker prevents
progress, report the specific error, attempted recovery and remaining work.
For each implementation step, record the game path exercised, command and
result, and the next action. Continue to that action within the authorised
scope. Avoid accumulating helpers that the driver never calls. Report a
blocker only when it prevents further work after a reasonable recovery
attempt. Do not claim completion while integration, coverage or reporting
is missing.
Respect any instruction to withhold intermediate updates.

Report changes to shared behaviour and their effects on existing decks to the
central project chat for review. Record relevant commits, tests and decisions
on the working branch. The central chat reviews on the user's return and
reports problems before making corrections, unless the user has already
authorised the fix. Chats cannot assume direct access to one another's messages.
