# MTG Decktester

- Gemeinsamen Regelkern und Pilotentscheidungen von deckbezogenen Prioritäten trennen. Deckspezifische Anpassungen im jeweiligen Projekt ablegen.
- Vor Simulationen müssen alle Karten des gewählten Pools im verwendeten Pilot implementiert und mit gezielten Regeltests geprüft sein. Fehlende Karten benennen und den Lauf stoppen. Keine stillen Ausschlüsse oder Platzhalter.
- Für landgeschützte kombinierte Aragorn-Hochtests gelten die Regeln in [docs/SWAP_TESTS.md](docs/SWAP_TESTS.md). GC- und Fast-Mana-Anzahl werden in diesen Hochtests nicht begrenzt. Die Grenzen gelten für spätere individuelle Swaps.
- Ergebnisse und Veröffentlichung nach [docs/REPORTING.md](docs/REPORTING.md) und [docs/GITHUB_PAGES.md](docs/GITHUB_PAGES.md) behandeln.
