# Berichtskonventionen

Alle Karten zuerst in einer gemeinsamen sortierbaren Tabelle, Kategorien danach optional. Alle geeigneten Spiele der angegebenen, kompatiblen Testkohorte verwenden; keine baseline-exklusiven Kartenwerte. Unterschiedliche Engine-/Gegnerkonfigurationen getrennt halten. Registrierung und Befunde nicht löschen. CSV enthält dieselben Daten wie HTML, einschliesslich Karten ohne ausreichende Beobachtungen.

## Drei Indizes und Ranking
Ein Spiel zählt pro Karte und Bedingung höchstens einmal. WR = Siege / gültige Spiele der jeweiligen Bedingung. Zusätzlich N, Siege und 95%-Wilson-Intervall zeigen.

1. **Drawn WR**: Karte in der behaltenen Starthand oder natürlich gezogen. Direkter Tutorzugriff zählt separat, nicht als natürlicher Draw.
2. **Played WR**: Karte gewirkt (auch wenn gecountert) oder als Land gespielt. Dies beschreibt Spielentscheidungen und ist kein isolierter kausaler Karteneffekt.
3. **T4 WR**: Karte in der behaltenen Starthand oder bis einschliesslich eigenem Zug 4 natürlich gezogen. Keine Bedingung, dass sie bis T4 ausgespielt wurde.

Je Index absteigend nach WR reihen. Gleichstände erhalten denselben Wettbewerbsrang: 1, 1, 3. Rank sum = Drawn rank + Played rank + T4 rank; kleiner ist besser. Gleichstände der Summe bleiben Gleichstände; alphabetische Reihenfolge nur zur Anzeige. Ränge nur innerhalb derselben angegebenen Kohorte. Für neue Swap-Tests gelten mindestens 100 natürliche Zugriffe und 40 bis einschliesslich Zug 4 je Karte als Ziel. Die historischen v06-Ränge ab N=20 bleiben historische Befunde. Neue Ränge bei fehlender Mindestabdeckung kennzeichnen und nicht als belastbare Bewertung verwenden. Fehlt ein Einzelrang, bleibt die Rangsumme leer. Commander hat keinen Drawn-/T4-Rang. Kein Ersatz fehlender Werte durch Null.

Overall WR: alle gültigen Spiele mit der Karte in der getesteten Deckliste, unabhängig vom Ziehen/Spielen. Karten auf dem Testboard ohne Einsatz haben keine WR. Globalen Deck-WR separat ausweisen. Nicht mit durchschnittlichen Karten-WRs verwechseln.

Tutored WR separat mit N und Ziel erfassen; sofern vorhanden Tutorname, Manaaufwand und Zugfenster 1–3/4–6/7–9/10+ ergänzen. Nicht höhere Zugriffshäufigkeit als stärkeren Karteneffekt werten. Pressure WR verwendet das beim natürlichen Ziehen aufgezeichnete Flag, niemals rückblickend den Ausgang. Avg winning turn when drawn umfasst nur Siege mit natürlichem Zugriff. Kein Loss-Bonus und keine Winrate-Gewichtung. Frühere gewichtete Kennzahlen nur mit expliziter, versionierter Definition und separat; für diesen Import nicht erfunden.

Remis sind keine Siege, bleiben im Nenner gültiger Spiele. Technische Abbrüche separat zählen und aus WR ausschliessen. Ein Zeit-/Rundenlimit ist nicht automatisch ein regelbedingtes Remis; gesondert protokollieren und standardmässig als unvollständig ausschliessen. Für Aragorn-Tests ist dessen Ausscheiden eine Niederlage; Gegnerkalibrierung spielt den Pod zu Ende.

## Farben
Kategorie bestimmt den Farbton, Herkunft dessen Helligkeit. Vergleichsanker immer explizit nennen (Import: v06-Liste). Herkunft ist unabhängig von aktiv/ausgeschlossen.

| Kategorie | Bestehend | Neu gegenüber Anker |
|---|---|---|
| Länder | #E5E7EB | #B8C0CC |
| Mana/Ramp | #D5EAD6 | #93C59A |
| Interaction/Protection | #E7DDF3 | #BA9FD5 |
| Kreaturen | #FFF1D6 | #E7C280 |
| Utility | #DCE9F4 | #9BBFDF |
| Commander | #FFE3AC | #E5BA63 |

Zusätzlich Origin=existing/new und Status als Text. OUT-Karten grau (#EEEEEE, Text #555555) mit sichtbarer Begründung/Evidenz, nie entfernen. Statusfilter darf die vollständige Liste nicht ersetzen. Lesbarer dunkler Text; Farbe ist nie die einzige Information. Leere Vorlage enthält keine erfundenen Beispielmesswerte. Neue Berichte sollen Tabellen sortierbar machen; die leere HTML-Datei definiert nur Struktur und Farben.

## Swap-Berichte

Für explorative und einschränkende Swaps gilt [SWAP_TESTS.md](SWAP_TESTS.md). Zusätzlich zur vollständigen Kartenliste Total-WR nach jeder vorgekommenen Land-, Ramp- und Kreaturenanzahl separat ausgeben. N und Siege je Gruppe nennen. Alle kompatiblen gültigen Partien berücksichtigen. Kategorien können sich überlappen. Varianten und Auswahlgrenzen dokumentieren. Keine Kartenwerte allein aus der Ausgangsliste. Fehlende Werte leer lassen.

## Klassifikation in Swap-Berichten

Die vollständige kombinierte Liste enthält bestehende und neue Karten mit denselben Spalten. Zusätzlich zu den Messwerten den automatisch ermittelten englischen Tag (Weak, Uncertain, Strong), den optionalen Nutzer-Override (Protected oder Strong), dessen Begründung und den wirksamen Status zeigen. Originalmesswerte bleiben unverändert. Stresstests sind jederzeit möglich. Stresswerte mit Szenario und N separat ausgeben. Fehlende Werte leer lassen.

Bei erneuter Exploration die wirksamen Tags, vorherigen Tags, Overrides und Änderungen der Einstufung zeigen. Alle vorgeschlagenen Austausche mit Begründung und Evidenz aufführen. Nutzerentscheidung als Pending, Approved oder Rejected erfassen. Nur Approved in die neue Deckliste übernehmen.

## Durchlaufgrenzen

Jeder Bericht enthält ausschliesslich Ergebnisse des bezeichneten Durchlaufs. Alle Maindeck- und Testboardkarten erscheinen mit ihren Messwerten und N aus diesem Durchlauf. Bestehende Karten erhalten durch neue Tests kein zusätzliches N aus früheren Durchläufen. Frühere Berichte bleiben separat verfügbar.

Einzige Ausnahme ist eine ausdrücklich beauftragte [Sample Extension](SWAP_TESTS.md#sample-extension) unter exakt gleichen Testbedingungen mit neuen Seeds. Quelllauf, Erweiterung und Gesamtergebnis samt N ausweisen. Keine doppelten Partien zählen.

## Stress Impact Report

Dieser gezielte Bericht ist zusätzlich zum vollständigen kombinierten Swap-Bericht verfügbar. Er listet nur besonders auffällige Karten mit positivem oder negativem Zusammenhang zwischen natürlichem Zugriff und Sieg unter Stress. Auch neue Karten sind berechtigt. Ohne hinreichende Daten keine auffälligen Karten behaupten.

Je Karte innerhalb desselben Durchlaufs und Szenarios Drawn WR (natürlicher Zugriff) und WR ohne natürlichen Zugriff berechnen, jeweils nur bei Partien mit Karte im Startdeck. N, Siege und Unsicherheit für beide Gruppen sowie die Differenz ausweisen. Wenn eine kompatible Referenz verfügbar ist, deren Differenz separat zeigen und die Änderung der Differenz unter Stress berechnen. Verfügbarkeit einer passenden Antwort, Einsatz und Erfolg ergänzen, soweit erfasst. Ein hoher Drawn WR allein belegt keinen kausalen Effekt auf das Stoppen einer Combo.

Auffälligkeit anhand der Grösse und Unsicherheit der Differenz beurteilen. Mindestabdeckung und Auswahlgrenze vor der Auswertung festlegen und im Bericht nennen. Kleine Stichproben und viele gleichzeitig geprüfte Karten erhöhen die Gefahr zufälliger Treffer. Bei unzureichender Evidenz als unsicher kennzeichnen. Sortierbare Liste mit beiden Vorzeichen und den üblichen Kartenfarben liefern. Vollständige Daten im normalen Bericht erhalten. Keine ungekennzeichnete Zusammenführung verschiedener Durchläufe.

## Abschluss jedes Berichts

Eine Next Step Recommendation mit begründeter Empfehlung und zwei bis drei passenden benannten Optionen aus SWAP_TESTS.md ausgeben. Den Nutzer nach der Auswahl fragen. Bei unzureichenden Daten die Unsicherheit nennen. Pause oder Abschluss ermöglichen. Keine Simulation oder Deckänderung automatisch starten.
