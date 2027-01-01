# MTG Decktester

## Branch policy

- Work directly on `main`. Do not create branches, including temporary,
  feature, documentation, test or publication branches. Do not create a
  pull request that requires a new branch.
- Check the current ref before writing. If an existing topic branch contains
  relevant work, inspect it and apply the required changes to `main` after
  checking for conflicts. Leave unrelated work intact.
- If writing to `main` is blocked, report the blocker. Do not create a branch
  as a workaround. Follow an explicit user instruction if the user changes
  this policy for a specific task.

Read [project principles](docs/PRINCIPLES.md) and the
[testing workflow](docs/WORKFLOW.md). For a new deck or development assignment
read [development and onboarding](docs/NEW_DECK_CHAT.md). Follow the user's
current assignment and its scope.

- Keep shared rules in the engine and deck priorities in projects/<deck>.
- Preserve other projects, historical results and explicit user overrides.
- Validate the actual game path before simulations. Do not skip unsupported
  cards or switch engines without an explicit instruction.
- Follow [reporting](docs/REPORTING.md) and
  [publication](docs/GITHUB_PAGES.md) for authorised test results.

- A blocked pool preflight is a development task. Follow the recovery
  procedure in [POOL_WORKFLOW.md](docs/POOL_WORKFLOW.md). Run focused
  game-path tests directly before registering them. Do not bypass the
  statistical simulation gate.

- Develop and run the necessary focused tests autonomously within the
  assigned scope. Fix failures and rerun before registering evidence.
  No separate approval is needed for routine verification.

- After implementing a card and passing its relevant game-path tests,
  register and approve it autonomously within the assigned scope.
  Confirm the pool preflight before authorised simulations.

- Before any statistical swap run, follow the aggregate budget and shortlist
  gate in [Swap Tests](docs/SWAP_TESTS.md). Do not launch exhaustive or
  long-running searches by default. Record planned and actual total games.

- No scope expansion to N > 300 per variant without a direct user command.
  The autonomous total budget is 5,000 games per assignment. Large projects
  may use up to 20,000 only with explicit budget authorisation. See
  [Swap Tests](docs/SWAP_TESTS.md). Never infer an N1000 command.

- Preserve user-specified pilot behaviour and access provenance. Before
  changing tutor priorities or metric definitions, read
  [Intended behaviour](projects/zurgo/INTENDED_BEHAVIOUR.md) and
  [Reporting](docs/REPORTING.md). Do not silently revert a user override.
  Add or run regression tests for affected paths.
