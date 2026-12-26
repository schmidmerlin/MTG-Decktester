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

Da alle Decks dieselbe Grösse haben und gleich viele Karten hinein- und hinausgehen, sind einzelne absolute Kartenbeiträge nicht eindeutig identifizierbar. Die Strafe wählt eine stabilisierte Lösung. Die Werte sind Modellkontraste und keine nachgewiesenen kausalen Einzelkarteneffekte oder legalen Einzeltausche. Starke gemeinsame Auswahl, wenige Varianten und Synergien können die Schätzungen verzerren. Ergebnisse bei fehlender Variation nicht zur Klassifikation verwenden. Die Stabilitätsintervalle und vorläufigen Tags werden im Bericht ausgegeben. Bei wichtigen Entscheidungen gepaarte Einzelvergleiche verwenden.

## Stabilität und Einstufung

Standardmässig werden 60 Bootstrap-Wiederholungen über Seed-Gruppen gerechnet. Gleiche Seeds verschiedener Varianten werden gemeinsam gezogen. Die Intervalle beschreiben die Stabilität der regularisierten Schätzungen. Sie sind keine kalibrierten kausalen Konfidenzintervalle. Die Zahl erfolgreicher Wiederholungen wird ausgegeben. Bei Bedarf lässt sich `--bootstrap` erhöhen. Dieser Schritt benötigt Rechenzeit und keine neuen Partien.

Schwellen für WR-Unterschiede werden relativ zur Grund-WR definiert. Für die Regression ist dies die geschätzte WR am Referenzdeck. Der relative Beitrag ist die Änderung in Prozentpunkten geteilt durch die Grund-WR in Prozent. Die vorläufige Schwelle ist das Maximum aus 2,5 % der Grund-WR und 50 % des Medians der absoluten geschätzten Beiträge variierender Karten. Beide Anteile sind Startwerte. Die Schwelle folgt damit der Effektverteilung und der Grund-WR. Stabile Beiträge oberhalb beziehungsweise unterhalb der Schwelle erhalten Strong beziehungsweise Weak. Sonst bleibt Uncertain. Die Schwellen benötigen Validierung an echten Decks.

Der Bericht enthält mögliche nächste Schritte. Vor einer Entscheidung die drei Karten-WRs und die unabhängige kurze Kartenerwartung prüfen. Situationsabhängigkeit bleibt eine separate fachliche Einschätzung. Hohe Played WR allein genügt dafür nicht.

## Stress Impact Report

`stress_report.py --reference ref.jsonl --stress stress.jsonl --out stress_report.json` vergleicht die Differenz zwischen Drawn WR und WR ohne natürlichen Zugriff in beiden Szenarien. Nur Karten mit ausreichender Abdeckung und auffälliger Veränderung erscheinen. Mit `--minimum` lässt sich die Mindestzahl pro Gruppe einstellen. Die praktische Stressschwelle beträgt 5 % der beobachteten Referenz-WR. Die Vorauswahl berücksichtigt zusätzlich den geschätzten Standardfehler. Die Ausgabe ist eine Vorauswahl für die Prüfung, ohne Kausalnachweis. Für Definition, Einschränkungen und Szenarien gilt [STRESS_TESTS.md](STRESS_TESTS.md). Bei gepaarten Seeds oder vielen Karten sind die einfachen Fehlergrenzen nur orientierend.

Mit `run.py --scenario NAME` Szenarien kennzeichnen. B3 unterstützt `--mix balanced` und `--mix control_heavy`. Mit `--pod` lässt sich eine feste Gegnerzusammensetzung prüfen. Ein Szenarioname allein verändert die Belastung nicht. Für einen sauberen Vergleich Deckzusammensetzung, Pilot, Sitzverteilung und Bedingungen kontrollieren.

## Varianten und Berichte

`swap_variants.py` erzeugt mit einem Seed eine Lab-Variante aus einer Deck-JSON und einer JSON-Liste von Kartengruppen als Board. Ohne Tagfilter bleiben Länder in der Zufallsauswahl. `--swaps` begrenzt die Anzahl pro Seite innerhalb der dokumentierten Startgrenzen. Mit `--tags`, `--out-tags` und `--in-tags` lassen sich ausdrücklich gewählte Einschränkungen anwenden. Auswahl und Seed werden in selection.json festgehalten. Die Lab-Daten verwenden abstrakte Karten und ersetzen keine Prüfung der Commander-Legalität oder Farbidentität. Vor Ausführung die erzeugte Liste prüfen.

`run_report.py RUN.jsonl --out neuer_ordner` erstellt einen kombinierten CSV-Bericht und summary.json für genau eine Kohorte. Die Zusammenfassung enthält Ergebnisse nach Land-, Ramp- und Kreaturenanzahl. Die Lab-Kategorien sind gegenseitig ausschliessende Kartentypen. Mehrfachtypen und MDFCs benötigen eine erweiterte Klassifikation im vollständigen Pilot. Der Bericht unterstützt derzeit keine Tutor- oder HTML-Ausgabe.

Neue Varianten können einzeln mit getrennten Seeds für die Auswahl und das Spiel ausgeführt werden. Die Regressionsauswertung liefert Hinweise für weitere Exploration und Sample Extensions. Sie startet keine zusätzlichen Partien automatisch. Qualitative Erwartungen und Nutzerfreigaben bleiben fachliche Entscheidungen.

Der kombinierte CSV-Bericht markiert geringe Nutzung oder grosse Unterschiede zwischen Drawn und Played als `situationality_review=Review`, sofern genügend Beobachtungen vorliegen. Die Differenzschwelle beträgt 25 % der beobachteten Grund-WR des Durchlaufs und dient der Vorauswahl. Eine fachliche Prüfung der Karte entscheidet über High Situationality. `Unassessed` bedeutet, dass keine solche Vorauswahl ausgelöst wurde.

## Relative Schwellen

Beispielhaft entsprechen 25 % einer Grund-WR von 60 % genau 15 Prozentpunkten. Bei 30 % Grund-WR sind es 7,5 Prozentpunkte. Diese 25 % gelten derzeit für die Vorauswahl bei Situationality. Die Regressions- und Stressschwellen haben eigene relative Startwerte. Prozentpunkte bleiben als zusätzliche Anzeige erhalten. Eine Normierung über höchste und niedrigste Karten-WR wurde wegen Ausreissern und wechselnder Stichproben nicht gewählt. Die relative Grund-WR ist stabiler, sofern sie ausreichend genau geschätzt ist. Bei sehr niedriger oder unzuverlässiger Grund-WR relative Werte vorsichtig interpretieren.

## Variantenplanung und Seeds

`swap_batch.py` erzeugt auf Wunsch mehrere Varianten mit ausgeglichener Kartenabdeckung. Bei jedem Tausch werden unter den am seltensten ausgewählten zulässigen Slots zufällig Karten gewählt. Das ist eine ausgeglichene Zufallsauswahl mit Abhängigkeit zwischen Varianten. Die Auswahl wird in selection.json gespeichert. Für unabhängige Zufallsswaps bleibt swap_variants.py verfügbar.

Jede Variante bleibt während ihrer Partien unverändert und wird mit ihrer Liste gespeichert. Für breite Exploration sind identische Spielseeds über alle Varianten optional. Sie erleichtern den Vergleich unter ähnlichen Bedingungen und können die Unsicherheit reduzieren, wenn die Zufallsabläufe vergleichbar bleiben. Für gezielte Einzelvergleiche sind gepaarte Seeds, Sitzpositionen und Gegner besonders sinnvoll. Auswahlseed und Spielseed getrennt halten. Neue unabhängige Seeds für eine Sample Extension verwenden.

`run_report.py` erzeugt report.html, cards.csv und summary.json im angegebenen neuen Ordner. Mit `--baseline` lassen sich neue Karten einfärben. Mit `--regression` lassen sich die Tags derselben Kohorte ergänzen. Die Ablage je Deck steht in [projects/README.md](../projects/README.md).

Die relativen Schwellen hier gehören zur Swap-Klassifikation und zur Stress-Vorauswahl. Für Bracket Contrast gilt separat die Standardisierung und der absolute Unterschied aus [BRACKET_CONTRAST.md](BRACKET_CONTRAST.md).


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
