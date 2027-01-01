# Sarkhan B3 – qualitative Spielanalyse

## Grundlage

N1000 korrigiert: 314 Siege, 670 Niederlagen, 7 Remis und 9 Rundenlimits. 991 gültige Partien, 31,7 % WR (95 % Wilson 28,9–34,6 %). Die vollständigen Kartenwerte stehen in [cards.csv](b3-n1000-corrected/report/cards.csv) und [report.html](b3-n1000-corrected/report/report.html). Drawn hat Vorrang. Played und T4 dienen ergänzend der Diagnose. Bedingte WRs erlauben keine isolierte Aussage über den Karteneffekt.

Zwölf zusätzliche Diagnosepartien, Seeds 971000–971011, Sitzrotation 0–3, aktueller Rift-Pilot (Commit c82dbe8). Vier Siege, acht Niederlagen. Diese kleine Stichprobe dient zur Untersuchung von Entscheidungen, nicht zur Schätzung neuer Karten-WRs. Die historischen N1000-Werte stammen aus einem früheren Pilotstand und wurden nicht mit der Diagnose gepoolt.

## Vorläufige Einordnung

| Ebene | Befund | Sicherheit |
|---|---|---|
| Pilot | Fiery Islet wird früh automatisch geopfert, sobald die Fähigkeit bezahlbar ist. In 6 von 12 Diagnosepartien wurde es geopfert, davon fünfmal in Zug 2 oder 4. | Hohe Sicherheit über Entscheidung, Auswirkung offen |
| Pilot | Shadowspear wird nur ohne angelegtes Equipment ausgerüstet und wählt den höchsten aktuellen Power-Wert. Eine spätere bessere Angriffsoption führt nicht zum Umrüsten. | Codebefund |
| Pilot | Mystic Remora wird bei jedem bezahlbaren Unterhalt weiterbezahlt. Es fehlt eine Abwägung gegen Entwicklung und erwartete gegnerische Spells. | Codebefund; Beitrag zur niedrigen WR offen |
| Deck | 34 reguläre Länder plus 4 modale Landoptionen, 23 Karten mit Manawert mindestens 5 inklusive modaler Karten. Hoher Bedarf an Entwicklung und farbigem Mana. | Struktur belegt, Stärke offen |
| Testsystem | B3-Gegner sind abstrahiert. Spell- und Ressourcenentscheidungen beeinflussen insbesondere Remora und Interaktion. Die Stärke dieser Verzerrung ist offen. | Modellgrenze |
| Karte | Sea Gate Restoration 29,6 % Drawn (N206), Shadowspear 32,1 % (N190), Cyclonic Rift 32,6 % (N184), Kindred Discovery 32,5 % (N200). Kein belastbarer Cut allein aus diesen Werten. | Hypothesen |

## Spielsituationen

Seed 971001: Fiery Islet wird in Zug 2 nach Command Tower geopfert, obwohl Herald's Horn und Frostcliff Siege in der Starthand liegen. Herald's Horn wird erst in Zug 4 gewirkt. Die tatsächliche Wirkung des früheren Opfers ist ohne Gegenprobe offen.

Seed 971002: Shadowspear wird in Zug 1 gewirkt. Fiery Islet wird in Zug 2 geopfert, um eine Karte zu ziehen. Bis Zug 4 wird Dragonspeaker Shaman gewirkt, Sarkhan in dieser Partie nicht. Hier ist die Priorität zwischen Kartenziehen und Manabasis prüfenswert.

Seed 971005: Rift wird im gegnerischen Endsegment überladen. Die Partie endet mit einem Kampfsieg in Zug 15. Ein einzelnes Beispiel belegt keine Wirkung der neuen Rift-Policy.

Von zwölf Partien endeten zehn durch Kampf oder Commanderschaden und zwei durch gegnerische Kombo. Sarkhan wurde in zehn Partien mindestens einmal gewirkt, erstmals im Median in Zug 4. Daraus folgt keine kausale Erklärung der Niederlagen.

## Karten und Modell

Mystic Remora 24,9 % Drawn (N197), 7,2 % T4 (N111): auffällig. Die bezahlbare kumulative Versorgung wird im Pilot immer bezahlt. Gegner bezahlen die Steuer bei ausreichendem Restmana automatisch. Frühe Remora und Gegnerentscheidungen gezielt überprüfen, bevor die Karte bewertet wird. Die T4-Zahl ist kein isolierter Effekt.

Sea Gate Restoration: Land- und Zaubermodus konkurrieren. Played umfasst beide. Einen möglichen Verlust an Mana und Kartenwert getrennt untersuchen.

Frostcliff Siege: Temur ist im Pilot fest gewählt. Jeskai als mögliche Kartenzieh-Option fehlt in der Entscheidung. Der Nutzen hängt vom Board ab.

Kindred Discovery und Reflections of Littjara profitieren von bereits entwickelten Boards. Höhere Played-Werte können durch die Auswahl günstiger Spielsituationen entstehen.

## Empfohlene Reihenfolge

1. Fiery-Islet- und Remora-Unterhalt mit Manabedarf und Handoptionen vergleichen. Deterministische Tests für frühe und späte Spielsituationen ergänzen.
2. Shadowspear-Umrüstung und Frostcliff-Moduswahl prüfen. Gegnerische Steuerentscheidungen separat auf Plausibilität prüfen.
3. Erst danach schwache Drawn-Slots und passende In-Kandidaten priorisieren. Statistische Swaps nur nach eigenem Auftrag.

Keine Deckänderung, kein neuer statistischer Test und keine Tutorprüfung vorgenommen.
