# MTG Decktester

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

- For the current Zurgo assignment, keep the shared engine and opponent
  profiles unchanged. Implement new cards in the deck project, test them
  in play, then refine the deck pilot based on observed issues.
