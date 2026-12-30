# Gandalf, Party Guest

- `submitted.txt` bewahrt die ursprüngliche Eingabe.
- `deck.txt` enthält die vorläufig gekürzte Hauptliste und das Testboard.
- `oracle.json` ist der Scryfall-Oracle-Snapshot vom 30.12.2026.
- `card_registry.csv` dokumentiert Identität und Legalität aller eingereichten Karten.
- `implementation_inventory.csv` enthält Fundstellen in bestehendem Code. Diese sind keine Freigaben.
- `roles.csv` dokumentiert die primäre Deckrolle.
- `B3_PREPARATION.md` beschreibt Testplan und offene Arbeiten.

Der Diagnosepfad ist ausdrücklich unvollständig. Ausführen der fokussierten Tests vom Repository-Stamm aus

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest projects.gandalf.tests.test_gandalf -v
```

Der vollständige Preflight muss bis zum Nachweis aller Spielpfade fehlschlagen

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.preflight
```

Oracle-Daten können mit `python3 -m projects.gandalf.fetch_oracle` aktualisiert werden. Quelle und Datum danach erneut prüfen und Tests wiederholen.
