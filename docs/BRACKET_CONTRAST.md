> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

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

Die Standardansicht zeigt Drawn und T4 in getrennten Ansichten. Played ist
optional über eine eigene Ansicht und die Kartendetails erreichbar. Jede
Ansicht zeigt alle Karten in einer sortierbaren Liste. Ein optionaler Filter
wählt die Richtung der Differenz aus. Die Differenz
ist B3 std. minus B4 std. Positive Werte bedeuten einen relativ höheren
standardisierten Effekt in B3, negative in B4. Gleiche und fehlende Werte
bleiben separat sichtbar.

Pro Karte erscheinen die Differenz, N für beide Brackets sowie B3 Rank Sum
und B4 Rank Sum. Die beiden Rangsummen addieren die Drawn-, Played- und
T4-WR-Ränge innerhalb des jeweiligen Brackets. Je Rang sind mindestens
20 Beobachtungen nötig. Fehlt ein Rang, bleibt die Summe leer. Kleinere
Summen sind besser. Die bisherige Contrast Rank Sum bleibt in den Daten
erhalten. Karten lassen sich suchen und Spalten sortieren. Ein Klick auf
den Kartennamen öffnet WR, N und standardisierte Effekte aller drei
Kennzahlen. Die Richtung ist deskriptiv und kein Signifikanztest.

`tools/bracket_contrast.py` erzeugt diese Ansicht bei neuen Läufen.
Bestehende Zusammenfassungen lassen sich mit
`python3 tools/bracket_contrast_views.py --summary <summary.json> --out <report.html>`
ohne neue Simulation darstellen. Die Quelldaten bleiben unverändert.

## Verwendung der Skalen

Die Standardisierung gilt für Bracket Contrast. Relative Winrates können die Deckbewertung ergänzen. Bei Swaps bleibt die tatsächliche Änderung der Deck-WR das primäre Ergebnis. Konfidenzintervalle und Stichprobengrössen werden separat beurteilt.

## Farbdarstellung

Die standardisierten B3-/B4-Effekte erhalten eine symmetrische Rot-Weiss-Grün-Skala. Null ist weiss, negative Werte rot und positive grün. Die Farbe erreicht bei −3 beziehungsweise +3 ihre maximale Stärke. Zahlen bleiben unverändert. Fehlende Werte bleiben leer und ungefärbt. Abs. und Rank Sum erhalten keine Vorzeichenfarbe.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
