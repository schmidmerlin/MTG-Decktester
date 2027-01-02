# Sarkhan B3 – Randomswap

## Umfang

Alle 28 Testboard-Karten wurden berücksichtigt. Je Block wurden fünf Karten zufällig eingewechselt und fünf aus 49 zulässigen Nichtland-Slots entfernt. Länder und registrierte geschützte Karten blieben im Deck. Die Auswahl bevorzugte unterrepräsentierte Kandidaten unabhängig vom Ergebnis. Die Ziele von 100 Drawn- und 40 T4-Beobachtungen wurden bei allen Kandidaten erreicht.

2'705 Versuche in 269 Blöcken, davon 2'690 gültige Partien (1'035 Siege, 1'632 Niederlagen, 23 Remis), 14 Rundenlimits und ein technischer Abbruch. Die WR der wechselnden Listen beträgt 38,5 %. Der N500-Baseline-Lauf wird getrennt ausgewiesen.

## Technischer Befund

Reality Shift konnte bei fehlendem legalem Ziel einen Fehler auslösen. Der Pfad wurde korrigiert und mit zwei Regressionstests geprüft. Der abgebrochene Versuch (Seed 2002576) ist aus den WR ausgeschlossen. Die Änderung betrifft nur zuvor fehlschlagende Pfade. Der Lauf wurde mit dem nächsten Seed fortgesetzt. 161 deterministische Tests bestanden.

## Einordnung

Die Kartenwerte verwenden alle gültigen Partien, in denen die jeweilige Karte im Startdeck war. Mehrere Karten ändern sich gleichzeitig. Die Werte identifizieren Kandidaten für gezielte Tests und belegen keinen isolierten Austausch-Effekt. Für die vollständige gemeinsame Tabelle siehe report.html und cards.csv. Auswahl und Deckzusammensetzung sind in selection.json dokumentiert.

## Nächste Schritte

1. Lathliss, Summon: Bahamut und Terror of Mount Velus mit geeigneten freien Slots gezielt prüfen.
2. Schwache Drawn-Slots wie Frostcliff Siege und Roiling Dragonstorm anhand der Spielweise prüfen. Geschützte Karten bleiben gesperrt.
3. Erst bestätigte Änderungen gemeinsam als feste Liste retesten.
