# Zurgo B4 · Land-Shortlist 5 × 6

## Ergebnis

30 legale Einzelwechsel wurden gegen dieselbe unveränderte 36-Land-Referenz
geprüft. Je Arm wurden 300 Partien versucht. Die 300 Referenzpartien
wurden einmal erzeugt und für alle Vergleiche wiederverwendet.

Die besten beobachteten Wechsel waren Verdant Catacombs oder Polluted Delta
für Mana Confluence mit je +0,67 Prozentpunkten (66 statt 64 Siege in
298 gültigen Paaren, approximatives 95%-Intervall −1,19 bis +2,53).
Flooded Strand oder Windswept Heath für Mana Confluence lagen bei
+0,34 PP (65 statt 64 Siege in 297 Paaren). Kein Wechsel hat ein vollständig
positives Intervall. Die Rangfolge ist vorläufig.

## Kandidaten

`candidates.csv` zeigt je IN und OUT die mittlere gepaarte Deck-WR-Differenz
über alle Gegenkandidaten. Positives OUT bedeutet, dass das Entfernen im
Mittel half. `swaps.csv` enthält alle 30 Paare in absteigender Reihenfolge.
Die gleichen Seeds und die gemeinsame Referenz erzeugen Abhängigkeiten.
Intervalle sind explorativ und nicht für Mehrfachvergleiche korrigiert.
Ein gemeinsamer Austausch mehrerer Karten wurde nicht getestet.

## Kartenwerte

`cards.csv` enthält alle Karten der getesteten Listen sowie nicht eingesetzte
Testboard-Karten mit leerer WR. Drawn, Played und T4 werden aus allen
gültigen Spielen mit der jeweiligen Karte im Deck gepoolt. Die Referenz
zählt einmal. Erfolgreich gefetchte Ziele zählen für alle drei Kennzahlen,
T4 bis Ende des eigenen vierten Zuges. Die natürlichen und gefetchten
Zugriffe bleiben in den Rohdaten unterscheidbar.

Bei der Nachprüfung wurde ein Erfassungsfehler entdeckt. Die Fetch-Ziele
wurden korrekt erfasst, die ausgespielte Fetch-Quelle fehlte bei Played.
Für Fetchländer selbst bleibt Played in diesem Bericht leer. Die Quelle
ist aus den gespeicherten Zusammenfassungen nicht eindeutig rekonstruierbar.
Die Erfassung wurde nach dem Lauf korrigiert und deterministisch getestet.
Es wurden keine zusätzlichen Partien simuliert.

## Aufwand und Grenzen

9'300 Versuche in 272,34 Sekunden. Davon 9'234 gültig, 63 Zuglimits und
3 technische Limits. Die gültigen Paare pro Wechsel liegen unter 300,
weil Limits ausgeschlossen und nicht ersetzt wurden. Kein N1000,
keine Wiederholung und keine zusätzliche Bestätigungsrunde.
Die aktive Deckliste bleibt unverändert.

Die Erfassungsänderung nach dem Lauf betrifft nur die Kennzahlen für
ausgespielte Fetch-Quellen. Die Partieausgänge und gepaarten Deltas bleiben
unverändert. Der Plan enthält die Quellhashes des tatsächlich verwendeten
Codes. Die korrigierte Fassung steht in `projects/zurgo/land_metrics.py`.
