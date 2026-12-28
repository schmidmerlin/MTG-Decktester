# MTG Decktester

Import des Commander Lab v0.6 mit B3/B4-Prototypen und Aragorn als Testprojekt. Keine neuen Simulationen beim Import. Die Engine bleibt experimentell; allgemeiner Kern und Aragorn-Pilot sind noch nicht vollständig entkoppelt.

- [Central Commander testing workflow](docs/WORKFLOW.md)
- [Swap-Testverfahren](docs/SWAP_TESTS.md)
- [Projektgrundsätze](docs/PRINCIPLES.md)
- [Anweisung zum Deckwechsel](docs/DECK_SWITCH.md)
- [Übergabe und offene Arbeit](docs/HANDOFF.md)
- [Berichtsregeln, Farben und Ranking](docs/REPORTING.md)
- [Deckformat und Ausschlüsse](docs/DECK_FORMAT.md)
- [Aktuelle Aragorn-Liste und Testboard](projects/aragorn/deck.txt)
- [Alle registrierten Karten](projects/aragorn/card_registry.csv)
- [Leerer Bericht](templates/report_empty.md), [Kartentabelle](templates/card_report_empty.csv), [HTML-Struktur](templates/report_empty.html), [Partientabelle](templates/game_report_empty.csv)
- [Übernommener v06-Code und Startbefehle](baseline_v06/README.md)

Der Aragorn-Adapter liest die aktuelle Projektliste. Die allgemeine Deckanbindung und der gemeinsame Regelkern bleiben in Entwicklung. Alte Ergebnisse und aktuelle Testeingabe getrennt halten. Keine automatische CI-Simulation.

## Zusatztests

- [Bracket Contrast](docs/BRACKET_CONTRAST.md) vergleicht standardisierte Effekte mit |B3 std. − B4 std.|.
- [Stresstests](docs/STRESS_TESTS.md) prüfen gezielte Belastungen. Sie sind in jeder Phase möglich.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](docs/GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.

## Archive

[Historical runs and retired analysis tools](archive/README.md) are outside the active engine and test directories.
