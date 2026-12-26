# Berichte über GitHub Pages veröffentlichen

GitHub zeigt HTML-Dateien im normalen Repository-Browser als Quelltext. Für die gerenderte Ansicht wird eine Kopie über GitHub Pages bereitgestellt. Die Originalberichte bleiben unter `projects/<deck>/results/<run-id>/`.

## Einmalige Einrichtung

1. Unter **Settings → Pages → Build and deployment** die bestehende Konfiguration prüfen. Ist bereits eine Pages-Quelle eingerichtet, diese beibehalten und die Berichte in deren veröffentlichte Struktur übernehmen.
2. Falls noch keine Quelle existiert, **Deploy from a branch**, Branch **main**, Ordner **/docs** auswählen und speichern. Für diesen Weg liegt die veröffentlichte Kopie unter `docs/reports/`. Falls nötig einmal `docs/.nojekyll` anlegen und committen, damit die statischen Dateien unverändert ausgeliefert werden.
3. Unter **Settings → Pages** die tatsächliche Seitenadresse prüfen. Ohne eigene Domain ist für dieses Repository `https://schmidmerlin.github.io/MTG-Decktester/` zu erwarten. Die Einrichtung erfordert Repository-Administratorrechte und eine für Pages geeignete Repository-Konfiguration.

## Bei jedem neuen Bericht

1. Bericht lokal prüfen. Originale und reproduzierbare Konfiguration unter `projects/<deck>/results/<run-id>/` speichern. Nur zur Veröffentlichung bestimmte Dateien auswählen. Keine Rohlogs, Zugangsdaten oder privaten Daten kopieren.
2. Bei der oben beschriebenen Branch-Quelle `report.html` und benötigte öffentliche Begleitdateien nach `docs/reports/<deck>/<run-id>/` kopieren. Relative Asset-Pfade erhalten. Bei einer vorhandenen Actions-Quelle die Dateien in das von ihr erzeugte Pages-Artefakt aufnehmen und den Workflow ausführen. Die Originale bleiben erhalten.
3. Originale und veröffentlichte Kopien gemeinsam committen und auf den konfigurierten Branch pushen. Bei Änderungen an einem Bericht auch seine Pages-Kopie aktualisieren. Keine alten Laufordner überschreiben.
4. Den erfolgreichen Pages-Deployment-Lauf unter **Actions** prüfen. Die tatsächliche Pages-URL im Browser öffnen und Tabellen, Sortierung sowie verlinkte Dateien kontrollieren. Erst danach den Pages-Link im Chat und in der Ergebnisübersicht angeben. Ist die Veröffentlichung blockiert, den Grund nennen und den Repository-Link als vorläufigen Quellenlink kennzeichnen.

Beispiel für die Branch-Quelle, vom Repository-Stamm aus. Platzhalter vor dem Aufruf ersetzen und nur vorhandene, freigegebene Begleitdateien kopieren.

```sh
deck=aragorn
run=2026-12-26-bracket-contrast-500
src="projects/$deck/results/$run"
dst="docs/reports/$deck/$run"
mkdir -p "$dst"
cp "$src/report.html" "$dst/report.html"
# Bei Bedarf freigegebene Begleitdateien ebenfalls kopieren
cp "$src/cards.csv" "$src/summary.json" "$dst/"
```

Erwarteter Link bei der Branch-Quelle ohne eigene Domain  
`https://schmidmerlin.github.io/MTG-Decktester/reports/<deck>/<run-id>/report.html`

Ein Repository-`blob`-Link ist ein Quellenlink und kein gerenderter Pages-Bericht. Bei einer anderen Pages-Quelle oder eigenen Domain gilt die in den Einstellungen angezeigte Adresse.
