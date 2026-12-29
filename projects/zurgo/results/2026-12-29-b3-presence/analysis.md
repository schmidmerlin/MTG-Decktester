# Zurgo B3 – Randomswap mit Präsenzvergleich

## Ergebnis

148 Varianten mit je 6 zufälligen Nichtland-Tauschen, 5'920 gestartete Partien.
5'847 gültige Partien ergeben 2'382 Siege, 3'464 Niederlagen und 1 Remis.
Die gesamte explorative Kohorte erreicht 40,74 % Deck-WR. 58 Partien
erreichten das Rundenlimit, 15 das technische Limit von 300 Permanents.
Beide Gruppen bleiben ausserhalb aller WR-Nenner.

Für alle 113 tauschbaren Karten wurde das Ziel von 500 gültigen Partien
mit und 500 ohne Karte erreicht. Das Minimum beträgt 586 mit und 506 ohne
Karte. Die 36 landfähigen Deckslots und der Commander blieben fix.
Für diese Karten ist die Präsenzdifferenz nicht bestimmbar.

## Methode

Sechs Nichtländer aus der Ausgangsliste wurden gegen sechs Karten des
50-Karten-Testboards getauscht. Der Commander bleibt separat. Varianten
werden auf die Ausgangsliste zurückgesetzt. Die zufällige Auswahl priorisiert
fehlende Präsenzbeobachtungen, mit einer Mindestwahrscheinlichkeit. Sie
verwendet keine Siege oder Niederlagen. Die 40 Partien je Variante rotieren
die Sitzposition. B3 nutzt die bestehende Python-Engine und ihre abstrakten
Gegnerprofile.

Δ WR = Siege mit Karte / gültige Partien mit Karte minus Siege ohne Karte /
gültige Partien ohne Karte, in Prozentpunkten. Drawn, Played und T4 werden
über alle gültigen Partien mit der Karte in der Startliste zusammengefasst.
Drawn umfasst behaltene Starthand und natürliche Draws. Played zählt
gewirkte Karten und gespielte Länder, auch gecounterte Spells. T4 endet
mit dem eigenen vierten Zug. Direkter Tutorzugriff wird getrennt erfasst.
Ein Spiel zählt pro Karte und Kennzahl höchstens einmal. Remis zählen im
Nenner ohne Sieg. WR-Intervalle sind 95%-Wilson-Intervalle. Δ-Intervalle
sind näherungsweise nach Variante geclustert. Es erfolgt keine Korrektur
für die Vielzahl der Kartenvergleiche.

## Einordnung

Ophiomancer (+5,53 pp), Hero of Bladehold (+4,65 pp) und Isshin
(+4,39 pp) zeigen die höchsten Präsenzdifferenzen. Die 95%-Intervalle
liegen bei +1,00 bis +10,06, +0,53 bis +8,77 und −0,06 bis +8,85 pp.
Ophiomancer liefert wiederholt Opfermaterial, Hero erzeugt beim Angriff
Tokens und Isshin vervielfacht Angriffstrigger. Das sind plausible
Synergien mit Zurgo. Die Werte belegen keinen isolierten Effekt.

Dire Tactics (−7,72 pp), Rising of the Day (−5,31 pp) und Talisman of
Hierarchy (−4,83 pp) liegen am unteren Ende. Dire Tactics kann in
Boardstates mit einem Human besonders effizient sein. Bei wenig gegnerischen
Zielen sinkt der Nutzen. Haste ist teilweise redundant, während Rising of the
Day weiterhin den legendären Bonus gibt. Beim Talisman sollte insbesondere
das frühe Manaangebot geprüft werden. Diese Erklärungen sind Hypothesen.
Aurelia, the Warleader zeigt trotz 52,11 % Drawn-WR −4,73 pp Präsenzdifferenz.
Die beiden Werte messen verschiedene Bedingungen.

Die Varianten unterscheiden sich gleichzeitig in sechs Karten. Andere
Karten, Synergien und die adaptive Auswahl beeinflussen die Differenzen.
Die Intervalle sind explorativ und berücksichtigen nicht alle
Abhängigkeiten. Die Gegner haben keine vollständigen individuellen
Decklisten und keine identifizierten Such- oder farbgebundenen Zauber.
Die 73 unvollständigen Partien können die Auswertung verzerren. Keine
Deckänderung wurde vorgenommen. Für konkrete Tausche sind gepaarte
Einzelvergleiche mit identischen Seeds, Sitzen und Gegnern nötig.

## Nachweise

- 181 gezielte und Regressionstests bestanden.
- Der Pool-Preflight war erfolgreich.
- 148 Deckgrössen und Deckhashes sowie die Quellenhashes geprüft.
- Die Partiennachweise wurden unabhängig zu allen Präsenz- und
  Kartenkennzahlen aggregiert und mit der Laufzusammenfassung verglichen.
- `games.csv` enthält je Partie Seed, Variante, Sitz, Ergebnis und
  Bitmasken für die vier Zugriffsbedingungen. Bit 0 entspricht dem ersten
  Eintrag in `evidence_cards.json`. Die Startlisten stehen in
  `selection.json`. Die Quellenhashes und Einstellungen stehen in
  `run.json`.
- Vorläufe mit Fehlern in Ajani-Auflösung, X-Mana-Prüfung und
  Zielbewertung ausgeschiedener Spieler wurden verworfen und nach
  Korrekturen neu gestartet. Auch die korrigierte T4-Zeitgrenze wurde
  für die gesamte abschliessende Kohorte neu erhoben.
