# Deck switch

Use [NEW_DECK_CHAT.md](NEW_DECK_CHAT.md) for development and
[DECK_FORMAT.md](DECK_FORMAT.md) for the deck and registry format.

Select the deck explicitly. Preserve other projects and keep testboard cards
outside the library until selected for a variant. Reuse shared rules and
implement deck-specific priorities in projects/<deck>. Record corrections
with expected behaviour, implementation and test references in the deck
folder. Validate the actual game path and opponent interactions before tests.

The Aragorn runner is not a universal adapter. Use the explicit adapter
contract in [the shell](../templates/deck_project/README.md). Do not inherit
Aragorn priorities silently. Variant selection follows [SWAP_TESTS.md](SWAP_TESTS.md).

For the current Zurgo assignment, leave the shared engine and opponent
profiles unchanged. Implement new cards in the deck project and test them
in play. Refine the Zurgo pilot after observing missed opportunities.
