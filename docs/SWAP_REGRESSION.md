# Regression für explorative Swaps

Der Lab-Runner protokolliert pro Partie Deckslots, Gegner, Sitz, Seed, Ergebnis und einen Fingerabdruck von Code und Gegnerkonfiguration. Für eine Auswertung müssen die Kartenregeln und der Pilot ebenfalls identisch sein. Die Slotnamen beziehen sich auf das jeweilige Kartenformat. Der aktuelle Lab-Pilot ist ein abstrakter Prototyp. Die Regression ersetzt keine Prüfung der Kartenregeln.

## Aufruf

Im Verzeichnis `baseline_v06/Lab` beispielsweise

```sh
PYTHONHASHSEED=0 python3 run.py B4 --deck variant.json --games 40 --seed 1000 --out variant.jsonl
python3 swap_regression.py variant.jsonl --baseline reference.json --out regression.json
```

Die JSONL-Dateien mehrerer Varianten desselben Durchlaufs können gemeinsam angegeben werden. Seeds müssen innerhalb der Kohorte eindeutig sein. Unterschiedliche Code- oder Konfigurationsfingerabdrücke werden abgewiesen. Alte Logs ohne die neuen Metadaten werden abgewiesen. Für eine Sample Extension gelten die Regeln in SWAP_TESTS.md.

## Auswertung

Eine logistische Regression mit L2-Strafe schätzt die relative Verbindung zwischen Karten im Startdeck und Sieg. Sitz und Gegnerzusammensetzung gehen als zusätzliche Einflussgrössen ein. Drawn-, Played- und T4-WR bleiben getrennte Berichtskennzahlen. Remis zählen als Nicht-Sieg. Limits und Fehler werden separat gezählt und ausgeschlossen.

Der JSON-Bericht enthält logistische Koeffizienten, die modellierte Änderung in Prozentpunkten am Referenzpunkt sowie die Zahl der Partien mit und ohne Karte. Die Standardstrafe beträgt 4 und ist mit `--penalty` einstellbar. Sie ist ein Startwert ohne empirische Kalibrierung. Konvergenz wird ausgewiesen.

Da alle Decks dieselbe Grösse haben und gleich viele Karten hinein- und hinausgehen, sind einzelne absolute Kartenbeiträge nicht eindeutig identifizierbar. Die Strafe wählt eine stabilisierte Lösung. Die Prozentpunktwerte sind Modellkontraste und keine nachgewiesenen kausalen Einzelkarteneffekte oder legalen Einzeltausche. Starke gemeinsame Auswahl, wenige Varianten und Synergien können die Schätzungen verzerren. Ergebnisse bei fehlender Variation nicht zur Klassifikation verwenden. Unsicherheitsintervalle und automatische Tags sind noch nicht implementiert. Bei wichtigen Entscheidungen gepaarte Einzelvergleiche verwenden.
