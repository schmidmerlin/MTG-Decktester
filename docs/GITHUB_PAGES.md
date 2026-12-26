# Berichte über GitHub Pages veröffentlichen

Die Originalberichte bleiben unter `projects/<deck>/results/<run-id>/`. Für die gerenderte Ansicht werden freigegebene Dateien nach `docs/reports/<deck>/<run-id>/` kopiert. GitHub zeigt HTML im normalen Dateibrowser als Quelltext.

## Einmalige Einrichtung

Unter **Settings → Pages → Build and deployment → Source** **GitHub Actions** auswählen. Der Workflow [Publish reports to GitHub Pages](../.github/workflows/publish-reports.yml) erstellt das Pages-Artefakt aus `docs/reports/` und veröffentlicht es. Repository-Administrationsrechte sind für die Einstellung erforderlich.

## Bei jedem neuen Bericht

1. Bericht lokal prüfen. Original und Laufkonfiguration im Ergebnisordner speichern. Nur zur Veröffentlichung bestimmte Dateien kopieren. Keine Rohlogs, Zugangsdaten oder privaten Daten veröffentlichen.
2. `report.html` und benötigte öffentliche Begleitdateien nach `docs/reports/<deck>/<run-id>/` kopieren. Relative Asset-Pfade erhalten. Bei Bedarf den Index im Workflow ergänzen.
3. Änderungen auf `main` pushen. Änderungen unter `docs/reports/` starten den Workflow automatisch. Alternativ unter **Actions → Publish reports to GitHub Pages → Run workflow** den Lauf für `main` starten.
4. Den erfolgreichen Deployment-Lauf unter Actions prüfen. Danach den Pages-Link öffnen und Tabellen, Sortierung sowie verlinkte Dateien kontrollieren. Den geprüften Pages-Link im Chat und in der Ergebnisübersicht angeben. Bei blockiertem Deployment den Grund und vorläufig den Quellenlink nennen.

Beispiel für den Kopiervorgang vom Repository-Stamm aus

```sh
deck=aragorn
run=2026-12-26-bracket-contrast-500
src="projects/$deck/results/$run"
dst="docs/reports/$deck/$run"
mkdir -p "$dst"
cp "$src/report.html" "$dst/report.html"
# Nur vorhandene, freigegebene Begleitdateien kopieren
cp "$src/cards.csv" "$src/summary.json" "$dst/"
```

Pages-Link ohne eigene Domain  
`https://schmidmerlin.github.io/MTG-Decktester/reports/<deck>/<run-id>/report.html`

Bei einer eigenen Domain die in Settings angezeigte Adresse verwenden.
