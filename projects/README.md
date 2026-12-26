# Deckprojekte

Jedes Deck liegt in einem eigenen Ordner unter `projects/<deck>/`.

- `deck.txt` und `card_registry.csv` beschreiben Liste und Kartenhistorie.
- `policy.md` und `corrections.md` enthalten bei Bedarf Spielprioritäten und dokumentierte Kartenkorrekturen.
- `tests/` enthält deckbezogene Eingaben, Prüfungen und Laufkonfigurationen.
- `results/<run-id>/` enthält `report.html` als lesbaren Bericht, optional `cards.csv`, `summary.json`, `regression.json` und die kleine Laufkonfiguration. Jeder Lauf hat einen eigenen Ordner.
- `history/` bewahrt ältere Berichte mit ihrer Herkunft.

Gemeinsamer Code und wiederverwendbare Regeln bleiben im gemeinsamen Engine-Bereich. Rohprotokolle und virtuelle Umgebungen bleiben lokal. Ergebnisse und die zur Reproduktion nötigen Konfigurationen werden nach Prüfung in GitHub eingecheckt. Keine geheimen Zugangsdaten einchecken.

Tests im Arbeitsbereich anhand eines aktuellen GitHub-Standes ausführen. Ergebnisse zuerst lokal prüfen, danach in den betreffenden Ergebnisordner übertragen und auf GitHub speichern. Die HTML-Berichte gemäss [GitHub-Pages-Anleitung](../docs/GITHUB_PAGES.md) veröffentlichen und im Chat auf die geprüfte Pages-Adresse verlinken.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](../docs/GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
