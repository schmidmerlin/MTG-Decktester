# Marang River Regent – Implementierung und Spielweise

## Befund

Im adaptiven Screening lag Marang mit 32,0% Drawn (N=100) am Ende des Sideboards. Die bisherige Implementierung liess den Eintrittseffekt vollständig aus. Der Drache hätte bis zu zwei andere Nichtland-Permanents auf die Hand ihrer Besitzer zurückgebracht. Die Omen-Seite wurde bei kleiner Hand im Hauptsegment vor anderen Spielzügen eingesetzt. Die frühere Screening-WR ist deshalb nur eingeschränkt interpretierbar.

Der korrigierte Pilot wählt bis zu zwei wertvolle gegnerische legale Ziele. Das Omen wird bei kleiner Hand genutzt, wenn keine andere proaktive Hauptphasen-Option vorliegt, oder im gegnerischen Endsegment. Wenn der Drache bezahlbar ist, wird dieser bevorzugt. Das Omen verwendet {3}{U}, zieht drei, wirft eine Karte ab und wird bei erfolgreicher Auflösung in die Bibliothek gemischt. Ein neutralisiertes Omen geht in den Friedhof. Das gegnerische Brett bleibt abstrakt modelliert.

## Gepaarter Test

Je 150 Spiele mit alter und korrigierter Pilotlogik, identische Seeds, Sitzrotation und B3-Gegner. In beiden Varianten ersetzt Marang Shadowspear. 300 geplante und 300 abgeschlossene Spiele, keine technischen Abbrüche oder Limits. Keine Änderung der Hauptliste.

| Kennzahl | Bisher | Korrigiert |
|---|---:|---:|
| Deck-WR | 38,0% (57/150) | 37,3% (56/150) |
| Drawn | 47,5% (19/40) | 47,5% (19/40) |
| Played | 54,5% (12/22) | 50,0% (11/22) |
| T4 | 38,9% (7/18) | 50,0% (9/18) |
| Drachenmodus gespielt | 14 | 20 |
| Omen gespielt | 8 | 2 |

Die gepaarte Deck-WR-Differenz beträgt −0,7 Prozentpunkte, näherungsweises 95%-Intervall −3,6 bis +2,3. Drei Paare gewannen nur bisher, zwei nur korrigiert. Die korrigierte Variante protokollierte 26 Eintrittsauslöser mit je zwei gewählten Zielen, einschliesslich Kopien. Beide Omen wurden aufgelöst, eines im gegnerischen Endsegment. Die wenigen Omen-Einsätze erlauben keine belastbare Modus-WR. Modus-WRs sind durch die Auswahl der Spielsituationen verzerrt.

## Einordnung

Der Implementierungsfehler ist belegt und korrigiert. Eine Verbesserung der Siegquote ist mit dieser Stichprobe nicht belegt. Die zwei Änderungen wurden gemeinsam getestet. Der korrigierte Drawn-Wert beruht auf nur 40 Zugriffen und ist mit den früheren Mehrfachswaps nicht direkt vergleichbar. Der Nutzen des Rückkehr-Effekts hängt auch davon ab, wie gut die abstrakten gegnerischen Permanents bewertet werden.

## Nächste Schritte

1. **Constrained Swaps** – falls eine Listenentscheidung ansteht, Marang mit korrigiertem Pilot gegen einen geeigneten Ersatz in der unveränderten Hauptliste prüfen. Das beantwortet die Austauschfrage direkter.
2. **Stress Test Request** – bei Bedarf die Bewertung der beiden Rückkehr-Ziele anhand konkreter gegnerischer Bedrohungen vertiefen. Kein weiterer Lauf ohne Auftrag.
