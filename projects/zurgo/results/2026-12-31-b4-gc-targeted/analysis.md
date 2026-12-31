# Zurgo B4 – gezielte GC-Einzelwechsel

## Ergebnis

Jeska's Will liegt im Mittel über die fünf getesteten Austausche vorne
(+0,60 Prozentpunkte), gefolgt von Orcish Bowmasters (+0,27) und
Vampiric Tutor (−0,13). Die approximativen Intervalle aller drei
Kandidatenmittel umfassen null. Auch kein einzelner Wechsel hat ein
vollständig positives 95%-Intervall. Die Liste bleibt unverändert.

Die besten Einzelwerte sind Jeska's Will für Firebender Ascension
(+1,01 PP), Untimely Malfunction (+1,00 PP) oder Karlach (+1,00 PP).
Orcish Bowmasters für Untimely Malfunction oder Karlach sowie
Vampiric Tutor für Teferi's Protection liegen bei +0,67 PP.
Die Schutzfunktion von Teferi's Protection spricht für das Beibehalten,
solange kein überzeugender Vorteil des Austauschs vorliegt.

## Design

Referenz ist die unveränderte 36-Land-Liste `b4-36-land-revert`.
Drei Kandidaten wurden einzeln gegen Dire Tactics, Untimely Malfunction,
Karlach, Fury of Avernus, Firebender Ascension und den bestehenden
Game Changer Teferi's Protection getestet. Die vier Nicht-GC-Slots
wurden anhand niedriger Drawn-/T4-Werte der vorangegangenen B4-Läufe
und ihrer Rolle ausgewählt. Karlach hat trotz schwachem Drawn-Wert
eine hohe Played-WR und ist deshalb ein unsicherer Cut.
Teferi's Protection ist ein bewusster GC-Vergleich.

Alle 15 Varianten und die einmal erzeugte Referenz erhalten 300
Versuche mit gleichen Seeds, Sitzen und Gegnern. 4'800 Versuche,
4'788 gültige Partien, 1'306 Siege, zwölf Rundenlimits, keine Fehler.
Limits werden ausgeschlossen. Je Vergleich verbleiben 298–299 gültige
Paare. Die Intervalle verwenden die gepaarten Siegdifferenzen.
Für Kandidatenmittel werden die fünf Austausche pro Seed gemittelt,
damit der gemeinsame Referenzseed nicht als unabhängige Beobachtung
mehrfach gezählt wird. Die Intervalle sind explorativ und nicht für
Mehrfachvergleiche korrigiert.

`swaps.csv` enthält alle 15 Einzelwechsel, `candidates.csv` die
Kandidatenmittel. `cards.csv` enthält alle Karten aus sämtlichen
gültigen Partien mit der jeweiligen Karte im Startdeck, inklusive
Drawn, Played, T4 und Tutorzugriffen. Fetch-Ziele sind bei Ländern
eingeschlossen. Diese bedingten Karten-WRs messen keinen kausalen
Einzelkarteneffekt. Die gepaarten Deck-Deltas sind für den konkreten
Wechsel aussagekräftiger.

Der bestehende Python-Pilot einschliesslich situationsbezogener
Tutorwahl wurde unverändert verwendet. 87 gezielte Regressionstests
und der GC-Pool-Preflight bestanden.
