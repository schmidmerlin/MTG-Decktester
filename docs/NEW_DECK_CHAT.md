# Development and onboarding

This is the entry point for deck development. The user's current assignment
sets the scope. Use the [project principles](PRINCIPLES.md) for architecture,
[deck format](DECK_FORMAT.md) for inputs and [testing workflow](WORKFLOW.md)
for simulations and review. [Pool validation](POOL_WORKFLOW.md) defines the
preflight contract. Do not start later assignments automatically.

## Scope of the Zurgo assignment

Keep the shared engine and opponent profiles unchanged. Implement new
cards in the deck project through existing interfaces and test them in
the game path. Let them play before refining deck-specific pilot choices
based on observed underperformance or missed abilities. Document limits.

## 0. Understand the project

Read the current branch, assignment and relevant project files. Inspect the
existing Python game loop, shared rules, opponent profiles and
[Aragorn adapter](../projects/aragorn/reference_adapter.py). Check the
[selected deck](../projects/README.md) and existing tests. Preserve useful
work and record what is implemented, partial or missing. Historical results
and other branches do not establish current readiness.

## 1. Connect a playable test path

When assigned engine integration, use the existing Python engine and the
[empty shell](../templates/deck_project/README.md). Connect a deterministic
scenario early, then a complete game path for an explicitly documented test
fixture. Exercise mana, casting, combat, opponent actions and game termination.
Validate the requested B3/B4 profiles through the adapter. Keep any diagnostic
fixture separate from the submitted deck. Do not silently skip cards or
switch to Forge. A fixture does not establish full-deck readiness.

## 2. Implement the selected cards

When assigned card implementation, inspect every selected card's Oracle text
and official rulings where needed. Check existing shared rules first. Implement
missing costs, conditions, targets, triggers, effects and relevant interactions.
For Zurgo, keep additions and pilot priorities in the deck project. Do not modify the shared engine or opponent profiles. Connect
each card to the game path and test positive and negative situations, including
pilot use. Record executable test references in the validation registry.
Metadata and isolated helpers do not establish readiness.

## 3. Validate play and run the requested tests

Complete preflight for the selected deck and profiles. Inspect pilot decisions
in targeted situations and diagnostics. When authorised, run the requested
diagnostic sample, longer validation and main tests. Use actual wins, record
draws, limits and errors separately, and keep model versions and seeds.
The [testing workflow](WORKFLOW.md) governs swaps, reviews and deck changes.
Follow [reporting](REPORTING.md) and [publication](GITHUB_PAGES.md).

## Progress

For each assigned milestone record the exercised game path, command, result,
remaining gaps and next action. Continue within the authorised scope until
its completion criteria are met. Report a genuine blocker with the error and
attempted recovery. Respect requests to withhold intermediate updates.
