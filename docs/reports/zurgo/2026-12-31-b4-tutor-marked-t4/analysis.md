# Zurgo B4 – Tutorprüfung gegen markierte Cuts

Ein Tutor ersetzt pro Partie eine der acht markierten Nichtlandkarten. Gleicher Seed- und balancierter Cut-Plan je Tutor. Ziel sind mindestens 50 natürliche T4-Zugriffe je Tutor.

| Tutor | T4 | Drawn | Played | Suchen | Ziele ausgespielt |
|---|---:|---:|---:|---:|---:|
| Demonic Tutor | 3/50 (6.0%) | 13/76 (17.105%) | 12/70 (17.143%) | 65 | 47 |
| Vampiric Tutor | 6/50 (12.0%) | 16/76 (21.053%) | 14/67 (20.896%) | 62 | 46 |
| Diabolic Intent | 2/50 (4.0%) | 11/77 (14.286%) | 10/72 (13.889%) | 64 | 48 |
| Enlightened Tutor | 5/50 (10.0%) | 15/76 (19.737%) | 13/68 (19.118%) | 62 | 56 |
| Gamble | 8/50 (16.0%) | 18/76 (23.684%) | 17/70 (24.286%) | 64 | 42 |
| Imperial Seal | 5/50 (10.0%) | 15/77 (19.481%) | 13/68 (19.118%) | 63 | 46 |

Alle Zielkarten und deren bedingte Siegquoten stehen in targets.csv. cards.csv enthält alle Karten über alle gültigen Partien, jeweils nur wenn sie im Deck waren. Die Rohdaten bewahren Suchziele und nachfolgende Plays. Die WR ist durch Spielsituation und Pilotentscheidungen selektiert. Unterschiedliche Stichproben und fehlende unabhängige Referenz begrenzen Deckvergleiche.

Technische und andere Ausgänge {'loss': 2510, 'win': 636, 'limit': 6, 'technical_limit': 2}.

## Einordnung

3'154 Versuche, 3'146 gültige Partien, sechs Rundenlimits und zwei technische
Limits. Die sechs Arme erreichten jeweils genau 50 T4-Zugriffe. Die
Referenz blieb die 36-Länder-Liste, mit genau einem markierten Cut pro Partie.
Die Cut-Reihenfolge ist zwischen Tutoren gleich und balanciert. Die Arme
enden nach Erreichen der T4-Abdeckung und haben deshalb leicht unterschiedliche N.

Gamble führt bei Drawn (18/76), Played (17/70) und T4 (8/50).
Vampiric Tutor folgt bei Drawn (16/76) und Played (14/67).
Die Unterschiede sind bei diesen kleinen bedingten Stichproben unsicher.
Die Werte erlauben keine isolierte kausale Bewertung eines Tutors.

## Tatsächliche Ziele

Über alle Arme wurde Sol Ring in 69 Partien gesucht und in 65
anschliessend gespielt, mit sechs Siegen in diesen 65 Spielen.
Warren Soultrader wurde 46-mal gesucht und 41-mal anschliessend gespielt,
mit 18 Siegen. Ainok Strike Leader wurde 44-mal gesucht und 44-mal
anschliessend gespielt, mit drei Siegen. Flawless Maneuver wurde 46-mal
gesucht und nur fünfmal anschliessend gespielt, mit zwei Siegen.
Die häufige Suche nach Flawless bei seltener Nutzung sollte anhand konkreter
Schutzfenster überprüft werden. Ein gehaltenes Schutzmittel kann sinnvoll
sein, seine Wirkung ist aus diesen Zahlen allein nicht nachweisbar.

Enlightened Tutor suchte am häufigsten Arabella (18), Arcane Signet (16)
und Phyrexian Altar (15). Die anschliessenden Plays waren 15 (5 Siege),
15 (0 Siege) und 13 (5 Siege). Vampiric Tutor und Imperial Seal
suchten jeweils häufig Warren Soultrader und Flawless Maneuver.
Die vollständigen Zuordnungen stehen in targets.csv. Zugriffe auf
Hand-Tutoren werden aus dem Suchereignis rekonstruiert, weil die Engine den
Handzugriff vor dem Suchereignis protokolliert. Bei Topdeck-Tutoren wird
der spätere Zugriff separat beobachtet. Played erfasst das ausgewählte
Kartenobjekt nach der Suche. Eine Karte kann ohne normalen Draw-Zugriff
auf anderem Weg gespielt werden, deshalb sind die Zähler getrennt.
Pro Ziel und Tutor zählt jede Partie höchstens einmal.

## Nächste GC-Vergleiche

Als Arbeitshypothesen für separate 1:1-Tests auf derselben Referenz
bleiben Jeska's Will für Dark Ritual, Bolas's Citadel für Endless Foot
Assault und Orcish Bowmasters für Untimely Malfunction. Teferi's Protection
bleibt vorerst im dritten GC-Slot. Die GC-Kandidaten werden hier nicht
gemeinsam eingesetzt und diese drei Wechsel wurden in diesem Tutorlauf
nicht getestet. Die verbleibenden Nicht-GC-Kandidaten bleiben im
[Testpool](../../GC_FINALISTS_20261231.md).
