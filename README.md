# MTG Decktester

Import des Commander Lab v0.6 mit B3/B4-Prototypen und Aragorn als Testprojekt. Keine neuen Simulationen beim Import. Die Engine bleibt experimentell; allgemeiner Kern und Aragorn-Pilot sind noch nicht vollständig entkoppelt.

- [Development and new decks](docs/NEW_DECK_CHAT.md)
- [Testing workflow](docs/WORKFLOW.md)
- [Project principles](docs/PRINCIPLES.md)
- [Reporting](docs/REPORTING.md) and [publication](docs/GITHUB_PAGES.md)
- [Deck format](docs/DECK_FORMAT.md)
- [Deck projects](projects/README.md)
- [Zurgo assignment](projects/zurgo/START_HERE.md)
- [Templates](templates/deck_project/README.md)
- [Legacy v06](baseline_v06/README.md)

Der Aragorn-Adapter liest die aktuelle Projektliste. Die allgemeine Deckanbindung und der gemeinsame Regelkern bleiben in Entwicklung. Alte Ergebnisse und aktuelle Testeingabe getrennt halten. Keine automatische CI-Simulation.

## Zusatztests

- [Bracket Contrast](docs/BRACKET_CONTRAST.md) vergleicht standardisierte Effekte mit |B3 std. − B4 std.|.
- [Stresstests](docs/STRESS_TESTS.md) prüfen gezielte Belastungen. Sie sind in jeder Phase möglich.

## Archive

[Historical runs and retired analysis tools](archive/README.md) are outside the active engine and test directories.
