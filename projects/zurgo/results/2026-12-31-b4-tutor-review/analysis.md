# Zurgo B4 – Tutor-Vergleich

Fünf einzelne Tutor-Eingänge, je 300 gültige Spiele. Jeder tauscht genau
eine Nichtlandkarte. Die 36 Länder und die 20 besten Karten nach
Drawn-WR der unabhängigen B4-Baseline bleiben geschützt. Alle Arme verwenden
denselben balancierten Schnitt-, Seed- und Sitzplan. Baseline:
2026-12-31-b4-seven-randomswap, baseline-cards.csv. Keine Deckänderung.

## Ergebnisse

| Tutor | Drawn | Played | T4 | Deck-WR |
|---|---:|---:|---:|---:|
| Gamble | 17/57 · 29,8% | 17/55 · 30,9% | 9/39 · 23,1% | 71/300 · 23,7% |
| Diabolic Intent | 13/56 · 23,2% | 13/51 · 25,5% | 7/38 · 18,4% | 67/300 · 22,3% |
| Enlightened Tutor | 13/56 · 23,2% | 13/53 · 24,5% | 8/38 · 21,1% | 67/300 · 22,3% |
| Demonic Tutor | 10/57 · 17,5% | 10/53 · 18,9% | 5/39 · 12,8% | 64/300 · 21,3% |
| Vampiric Tutor | 9/57 · 15,8% | 9/55 · 16,4% | 4/39 · 10,3% | 63/300 · 21,0% |

Alle Intervalle stehen in tutors.csv.

Drawn ist das primäre Signal. Die Stichproben sind klein und über die Arme
gepaart. Die Werte belegen keinen sicheren Sieger. Insbesondere stellen
einzelne Paarzellen in pairs.csv nur wenige Spiele dar. Die Deck-WR ist
deskriptiv und enthält überwiegend Spiele ohne gezogenen Tutor.

## Pilot

Der Pilot nutzt geglättete Baseline-Drawn-WR als Prior, ergänzt um Mana,
verfügbare Karten, Boardbreite, Todesauslöser, Schutz und legale
Removal-Ziele. Skullclamp erhält einen Abschlag und kann bei vorhandenen
Tokens weiterhin gewählt werden. Diabolic Intent erfordert eine Kreatur als
zusätzliche Kosten und wählt ein entbehrliches Opfer. Topdeck-Tutoren und
Hand-Tutoren werden getrennt behandelt. Die Engine nutzt weiterhin ihre
bestehenden Hauptphasen-Entscheidungen; optimale Endstep-Timing-Entscheidungen
werden hier nicht separat modelliert.

## Nachweise und Grenzen

81 gezielte Regressionstests bestanden. 1'500 gültige Spiele, sechs technische
Limits ausgeschlossen. Die endgültige Grundkohorte hat 1'506 Versuche. 140 gezielte Ersatzversuche erweiterten den zunächst zu engen Schnittpool um vier Nichtländer. Ein technischer Ersatzversuch wurde verworfen und der ursprüngliche gültige Fall beibehalten. Frühere
Versuche wurden nach einer Korrektur der Zielbewertung verworfen und nicht
zusammengezählt. Insgesamt sind 3'981 Versuche aufgezeichnet, einschliesslich
2'191 früherer Versuche, 284 Korrektur- und Diagnoseversuchen. Bei unterbrochenen Jobs können weitere bereits
gestartete Versuche fehlen. Die früher vermutete fehlende Topdeck-Protokollierung
war bereits im gemeinsamen Code vorhanden. Ein zusätzliches Search-Log wurde
entfernt. Die endgültige Kohorte nutzt nur den gemeinsamen Search-Eintrag.

Die Kartenliste und Ergebnisse aller Karten stehen in cards.csv. tutors.csv
enthält die fünf Tutor-Werte, pairs.csv die tatsächlich getesteten Cuts,
sources.csv die beobachteten Tutorzugriffe. Die Zugriffe zählen pro Partie
und Karte höchstens einmal. Die Rohdaten enthalten keine vollständige
Zeitverteilung der Suchentscheidungen.

## Empfehlung

Gamble ist nach Drawn die erste Hypothese, gefolgt von Diabolic Intent.
Intent verliert bei leerem Board seine Einsatzmöglichkeit, Gamble kann die
gesuchte Karte abwerfen. Demonic ist ohne Opfer und Abwurfrisiko flexibler.
Enlightened ist auf Artefakte und Verzauberungen beschränkt. Die Liste bleibt
unverändert. Ein kleiner kontrollierter Vergleich der Finalisten kann bei
Bedarf die konkrete Slotentscheidung prüfen.
