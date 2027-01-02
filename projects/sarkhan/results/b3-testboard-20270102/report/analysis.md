# Sarkhan B3 – Auswertung

Die Hauptliste bleibt unverändert. Drawn ist die primäre Kartenkennzahl. Die Werte stammen aus allen kompatiblen Varianten mit der jeweiligen Karte in der Startliste.

## Umfang

24 Kandidaten × 3 Out-Slots × 40 Partien, 40 Referenzpartien, drei Finalisten × 180 und 180 Referenzpartien. Das ergibt 3’640 ausgewertete Spielplätze. Die Referenzen und Varianten verwenden gemeinsame Seeds und Sitzplätze. Dadurch sind die Beobachtungen zwischen Varianten korreliert.

7 Rundenlimits sind ausgeschlossen. Zwei technische Fehler wurden nach Korrektur wiederholt. Zusätzlich wurden 480 durch Implementierungskorrekturen überholte Partien verworfen. Die separate Remora-Policy-Prüfung umfasste 600 Partien. Einschliesslich Diagnose und technischer Abbrüche wurden 4’923 Spielversuche gestartet.

## Mystic Remora

Im separaten Vergleich N300 je Pilotvariante ergaben beide 119 Siege, 177 Niederlagen, 2 Remis und 2 Limits. Die Variante mit Vorrang für Sarkhan bei bezahlbarem Kommandeur ab dem zweiten Unterhalt ergab keinen Unterschied in der Gesamtbilanz. Im aktuellen Piloten wurde Remora in 13 gültigen Partien in T1 gewirkt. In 12 davon zog sie mindestens eine Karte, insgesamt 38 Karten. Bei 50 späteren Einsätzen zog sie in 25 mindestens eine Karte, insgesamt 54. Das sind kleine, bedingte Stichproben.

Der Pilot wägt Unterhaltskosten, Entwicklung und jüngste gegnerische Nichtkreaturen-Zauber ab. Das Modell lässt Gegner bei verfügbaren vier Mana bezahlen. Es modelliert die Kartenwahl der Gegner abstrakt. Unterlassene Zauber aus Angst vor Remora werden nicht separat als Vorteil gemessen.

## Finalisten

| In | Out | Drawn im Nachtest | Gepaarte Deck-WR-Differenz |
|---|---|---:|---:|
| Blast-Furnace Hellkite | Mystic Remora | 54.5% (N=33) | +2.2 pp (N=178) |
| Lathliss, Dragon Queen | Shadowspear | 53.8% (N=26) | +0.0 pp (N=178) |
| Roiling Dragonstorm | Mystic Remora | 37.1% (N=35) | -1.1 pp (N=178) |

Blast-Furnace Hellkite ist der interessanteste nächste Kandidat. Die geringe gepaarte Differenz reicht für einen bestätigten Austausch von Remora nicht aus. Lathliss ist gegen Shadowspear ebenfalls interessant. Roiling Dragonstorm zeigt im Nachtest keinen Vorteil gegenüber Remora. Die drei Auswahlentscheidungen beruhen auf einem kurzen Screening und unterliegen Auswahlverzerrung.

## Grenzen

Die Karten-WR ist eine bedingte Beobachtung und kein kausaler Austauscheffekt. In Screening-Varianten wiederholen sich Seeds, weshalb die gepoolten N keine unabhängigen Partien repräsentieren. Insbesondere niedrige Played-N erlauben keine belastbare Beurteilung.

Das Lab bildet gegnerische Karten und Länder abstrakt ab. Magmatic Hellkite verwendet eine lokale 60%-Annahme für ein verfügbares Nichtstandardland bei mindestens zwei Ländern. Der Verlust einer Manaquelle und der Betäubungszähler werden angenähert. Flash, Zielwahl, Kopien, Goad und Zauberreihenfolgen verwenden vereinfachte Pilotentscheidungen. Die deterministischen Tests decken ausgewählte Pfade ab.

## Nächste Schritte

1. Blast-Furnace Hellkite gegen Mystic Remora nur bei ausdrücklichem Auftrag gezielt auf frischen Seeds bestätigen.
2. Lathliss gegen Shadowspear als zweite Option prüfen, falls die Rollenverschiebung erwünscht ist.
3. Die Hauptliste erst nach Zustimmung ändern.
