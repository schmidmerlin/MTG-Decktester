# MTG Decktester

Use [the central workflow](docs/WORKFLOW.md) for test and review decisions.
For a new deck, first read [the new-chat work order](docs/NEW_DECK_CHAT.md)
and copy [the empty project shell](templates/deck_project/README.md).
The [Aragorn reference adapter](projects/aragorn/reference_adapter.py)
shows the integration contract with the existing game loop.

- Gemeinsamen Regelkern und Pilotentscheidungen von deckbezogenen Prioritäten trennen. Deckspezifische Anpassungen im jeweiligen Projekt ablegen.
- Vor Simulationen müssen alle Karten des gewählten Pools im verwendeten Pilot implementiert und mit gezielten Regeltests geprüft sein. Fehlende Karten benennen und den Lauf stoppen. Keine stillen Ausschlüsse oder Platzhalter.
- Für landgeschützte kombinierte Aragorn-Hochtests gelten die Regeln in [docs/SWAP_TESTS.md](docs/SWAP_TESTS.md). GC- und Fast-Mana-Anzahl werden in diesen Hochtests nicht begrenzt. Die Grenzen gelten für spätere individuelle Swaps.
- Ergebnisse und Veröffentlichung nach [docs/REPORTING.md](docs/REPORTING.md) und [docs/GITHUB_PAGES.md](docs/GITHUB_PAGES.md) behandeln.

## New cards and test execution

For every deck and test type, adding a card automatically includes the work
needed to implement and validate it. User approval of a test authorises this
work. Do not stop at an inventory of missing cards or request another approval.

Follow [the global pool workflow](docs/POOL_WORKFLOW.md). Reuse shared rules,
implement missing mechanics in the shared engine where reusable, and keep
deck-specific priorities and integration tests in the deck project. Run targeted
tests and quick games, fix failures and repeat. Then run the authorised test,
check coverage, report and publish. Stop only for a genuine blocker that cannot
be resolved within the task scope. Never fabricate results or bypass validation.

## Qualitative card ratings

Set Strong, Uncertain and Weak in the chat using card text, deck fit and all three observed metrics with their sample sizes. Assess situational cards in context. Record a short reason for every card. Keep measured statistics and model diagnostics separate. Follow docs/SWAP_TESTS.md for overrides and reporting.
