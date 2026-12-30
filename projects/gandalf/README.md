# Gandalf, Party Guest

Jeskai Wizards, B3. Die Hauptliste enthält 99 Karten plus Commander. Das Testboard enthält 44 Kandidaten. Vier gestrichene Karten bleiben separat in `deck.txt` dokumentiert. `submitted.txt` bewahrt die ursprüngliche Eingabe.

## Aktueller Stand

Die Deckliste bleibt unverändert. Der strategische Pilot ist die Standardwahl der Kommandozeile. `--pilot baseline` reproduziert die frühere Spielweise. [Spielweisenprüfung](PILOT_REVIEW.md) beschreibt Entscheidungen, Grenzen und nächste Schritte.

Der strategische B3-Lauf erreichte 67 Siege, 229 Niederlagen und 4 Zuglimits. Die WR beträgt 22,64 % unter 296 entschiedenen Partien. Der frühere Lauf bleibt separat erhalten.

## Ausführen

Vom Repository-Stamm aus

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.preflight
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s projects/gandalf/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.compare_pilots --out /tmp/gandalf_pilot_review
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.run_b3 --pilot strategic --games 300 --seed 920000 --out /tmp/gandalf_b3_new.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.report /tmp/gandalf_b3_new.jsonl /tmp/gandalf_report --label "Gandalf B3 Strategic"
```

Ausgabedateien für Partien dürfen noch nicht existieren. Die Spielpfade liegen im Deckprojekt, Lab-Core und Gegnerprofile bleiben unverändert.

## Nachweise

- `oracle.json` und `card_registry.csv` dokumentieren den Oracle-Snapshot und die Namenskorrektur Cadric, Soul Kindler.
- `pilot_validation.json` verknüpft 144 Karten mit ausführbaren Tests. Cast-Tests belegen keine vollständige Regelabdeckung.
- `results/b3_n300/` enthält die historische Referenz.
- `results/b3_strategy_n300/` enthält den neuen Bericht, alle Karten als CSV, kompakte Partieergebnisse, Seeds und Quellenhashes sowie den gepaarten Vergleich.
- `results/pilot_review/` enthält die kleinen gepaarten Diagnosen und vollständige Ereignis- und Entscheidungslogs für vier Seeds je Pilot.

## Kennzahlen und Grenzen

Drawn zählt tatsächliches Ziehen inklusive Starthand. Tutor- und Auswahlzugriffe zählen nicht als Ziehen. Played zählt das Spielen eines Landes oder Wirken eines Zaubers, auch wenn er später neutralisiert wird. T4 zählt gezogene Karten bis Ende des vierten eigenen Zuges. Jede Karte zählt höchstens einmal pro Partie und Kennzahl. Limits werden separat ausgewiesen und aus WR-Nennern ausgeschlossen. Bedingte WR erlauben keine kausale Bewertung einzelner Karten.

Das Modell verwendet abstrahierte Gegneraktionen und Prioritätsfenster. Komplexe Stapelinteraktionen und seltene Testboard-Sonderfälle sind nur teilweise abgesichert. Die Testboard-Karten wurden im N300-Lauf nicht gespielt.
