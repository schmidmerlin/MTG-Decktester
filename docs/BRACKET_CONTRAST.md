# Bracket Contrast

## Zweck und Einsatz

Bracket Contrast ist ein optionaler Zusatztest für das unveränderte Grunddeck. Er sucht Karten, deren standardisierte Abweichung von der jeweiligen Deck-Winrate sich zwischen zwei Brackets stark unterscheidet. Er kann unabhängig von Exploratory Swaps, eingeschränkten Swaps und Stresstests ausgeführt werden. Er erzeugt Prüfkandidaten und ändert keine Karten oder bestehenden Tags automatisch.

Zunächst B3 und B4 vergleichen. B2/B3 oder B4/B5 erst verwenden, wenn beide Gegnermodelle dafür validiert sind. Pro Bracket höchstens 300 Partien je Testfall. Dasselbe Deck, derselbe Commander, dieselbe Pilot- und Kartenlogik und dieselbe Engine-Version verwenden. Das Testboard bleibt draussen. Die dokumentierten Gewichte und Tischzusammensetzungen des jeweiligen Brackets bleiben erhalten. Seeds und Sitzverteilung möglichst paaren und dokumentieren. Die Gegnerprofile dürfen sich zwischen Brackets entsprechend ihrer Definition unterscheiden.

Alle Karten erfassen. Ein Spiel zählt je Karte und Kennzahl höchstens einmal. Aragorns Ausscheiden zählt im Decktest als Niederlage. Remis bleiben im Nenner gültiger Spiele. Limits und technische Fehler separat ausweisen und aus den Winrates ausschliessen.

## Berechnung

Für Drawn, Played und T4 getrennt berechnen. Die Definitionen der drei Kennzahlen stehen in [REPORTING.md](REPORTING.md). Je Bracket ist die Basis die Deck-Winrate aller gültigen Partien dieses Brackets.

- B3 Effect (pp) = Karten-WR in B3 minus Deck-WR in B3.
- B4 Effect (pp) = Karten-WR in B4 minus Deck-WR in B4.
- Standardized Effect = Effect in pp geteilt durch die Standardabweichung der Karteneffekte desselben Brackets und derselben Kennzahl.
- Abs. Effect = |B3 Standardized Effect − B4 Standardized Effect|.

Die Stichproben-Standardabweichung wird je Kennzahl auf der gemeinsamen Kartenmenge mit mindestens 20 Beobachtungen in beiden Brackets berechnet. Sie wird um den Mittelwert der Effekte geschätzt. Der einzelne Effekt wird für die Standardisierung nicht zusätzlich um diesen Mittelwert zentriert. So bleibt die Deck-WR der Nullpunkt. Bei weniger als zwei geeigneten Karten oder Streuung null bleibt der standardisierte Effekt leer. Rohwerte in Prozentpunkten und die verwendeten Skalen in CSV/JSON speichern.

Der absolute Unterschied misst die Veränderung zwischen den standardisierten Effekten. Gleiche Effekte ergeben null, auch bei hohen Werten. Vorzeichenwechsel erhöhen den Unterschied. Da jedes Bracket separat skaliert wird, beschreibt der Wert relative Unterschiede innerhalb der jeweiligen Verteilung. Die Werte sind beobachtete Zusammenhänge und keine isolierten kausalen Karteneffekte. Standardisierung ersetzt keine Unsicherheitsprüfung.

## Rangsumme

Für jede der drei Kennzahlen nach standardisiertem Abs. Effect absteigend rangieren. Gleichstände erhalten denselben Wettbewerbsrang (1, 1, 3). Rank Sum ist die Summe der drei Ränge. Kleinere Summen stehen zuerst. Bei gleicher Summe alphabetisch anzeigen, ohne den Rang zu verändern.

Für die explorative Rangbildung mindestens 20 Beobachtungen je Kennzahl und Bracket verlangen. Fehlt ein Effekt oder ein Rang, bleibt die Rank Sum leer. Das bestehende Abdeckungsziel von 100 Drawn und 40 T4 je Bracket separat prüfen. Bei geringer Abdeckung die Ergebnisse als vorläufig kennzeichnen. Keine fehlenden Werte durch null ersetzen.

## HTML-Ausgabe

Eine gemeinsame sortierbare Tabelle für alle Karten verwenden. Keine separaten Tabellen pro Kennzahl. Reihenfolge der Spalten

| Rank Sum | Card | Drawn B3 Effect | Drawn B4 Effect | Drawn Abs. Effect | Played B3 Effect | Played B4 Effect | Played Abs. Effect | T4 B3 Effect | T4 B4 Effect | T4 Abs. Effect |
|---|---|---|---|---|---|---|---|---|---|---|

Alle Spalten auf- und absteigend sortierbar machen. Standard ist Rank Sum aufsteigend, fehlende Werte zuletzt. WR, N, Siege, 95%-Wilson-Intervalle, Einzelränge und Deck-WR je Bracket bleiben in CSV/JSON und bei Bedarf im Detailbereich verfügbar. Die Haupttabelle zeigt standardisierte B3-/B4-Effekte und deren absoluten Unterschied je Kennzahl. Die absoluten WR und N nicht als eigene Spalten der Haupttabelle anzeigen. Deck-WR und Anzahl gültiger Partien je Bracket im Berichtskopf nennen. Engine-Version, Seeds, Profile und Testbedingungen dokumentieren. Inkompatible Kohorten nicht zusammenrechnen.

Vor einer Empfehlung auffällige Karten kurz anhand ihrer Funktion plausibilisieren. Hohe Kontraste können auch durch kleine Stichproben entstehen. Auffällige Karten als Kandidatinnen für weitere Prüfung nennen. Nutzer-Overrides bleiben erhalten.

## Verwendung der Skalen

Die Standardisierung gilt für Bracket Contrast. Relative Winrates können die Deckbewertung ergänzen. Bei Swaps bleibt die tatsächliche Änderung der Deck-WR das primäre Ergebnis. Konfidenzintervalle und Stichprobengrössen werden separat beurteilt.

## Farbdarstellung

Die standardisierten B3-/B4-Effekte erhalten eine symmetrische Rot-Weiss-Grün-Skala. Null ist weiss, negative Werte rot und positive grün. Die Farbe erreicht bei −3 beziehungsweise +3 ihre maximale Stärke. Zahlen bleiben unverändert. Fehlende Werte bleiben leer und ungefärbt. Abs. und Rank Sum erhalten keine Vorzeichenfarbe.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
