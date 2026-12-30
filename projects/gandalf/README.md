# Gandalf, Party Guest

Jeskai Wizards, B3. Die Hauptliste enthält 99 Karten plus Commander. Das Testboard enthält 44 Kandidaten. Die vier vorläufig gestrichenen Karten stehen separat in `deck.txt`. Die ursprüngliche Eingabe ist in `submitted.txt` erhalten.

## Ausführen

Vom Repository-Stamm aus

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.preflight
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s projects/gandalf/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.run_b3 --diagnostic --games 12 --out /tmp/gandalf_diag.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.run_b3 --games 300 --seed 920000 --out /tmp/gandalf_b3.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.report /tmp/gandalf_b3.jsonl /tmp/gandalf_report
```

Ausgabedateien für Partien dürfen noch nicht existieren. Der reguläre Lauf führt den Preflight aus. Die Spielpfade liegen im Deckprojekt, Lab-Core und Gegnerprofile bleiben unverändert.

## Nachweise

- `oracle.json` enthält den Oracle-Snapshot vom 30.12.2026. `card_registry.csv` dokumentiert die eingereichten Karten und die Namenskorrektur Cadric, Soul Kindler.
- `pilot_validation.json` verknüpft 144 ausgewählte Karten mit ausführbaren Tests. Die Tests decken Kartenpfade und ausgewählte Interaktionen ab. Ein bestandener Cast-Test belegt keine vollständige Regelabdeckung.
- `results/b3_n300/` enthält den sortierbaren Bericht, alle Karten als CSV, die einzelnen kompakten Partieergebnisse, Diagnoseereignisse, Seeds und Quellenhashes.
- `cohort.jsonl` speichert pro Partie die Kartenindizes für Drawn, Played und T4. Die Zuordnung steht in `run.json`.

## Auswertung

Der Lauf umfasst 300 angesetzte Partien. 52 Siege, 242 Niederlagen und 6 Partien am Zuglimit ergeben 17,69 % WR unter 294 entschiedenen Partien. Limits werden separat ausgewiesen und aus den WR-Nennern ausgeschlossen.

Drawn zählt tatsächliches Ziehen inklusive Starthand. Tutor- und Auswahlzugriffe zählen nicht als Ziehen. Played zählt das Spielen eines Landes oder Wirken eines Zaubers, auch wenn er später neutralisiert wird. T4 zählt gezogene Karten bis Ende des vierten eigenen Zuges. Jede Karte zählt höchstens einmal pro Partie und Kennzahl. Commander und Testboard haben keine Drawn-Beobachtungen. Bedingte WR erlauben keine kausale Bewertung einzelner Karten.

## Grenzen

Das Modell verwendet abstrahierte Gegneraktionen, Prioritätsfenster und eine heuristische Pilotentscheidung. Es ist keine vollständige Magic-Regelengine. Insbesondere komplexe Stapelinteraktionen, alternative Kosten und seltene Sonderfälle des Testboards sind nur teilweise durch deterministische Pfade abgesichert. Die Testboard-Karten wurden nicht in der N300-Kohorte gespielt. Die berichteten Werte gelten für diese Modellversion und die unveränderte B3-Referenz. Für einen Kartenvergleich sind gezielte gepaarte Tests erforderlich.
