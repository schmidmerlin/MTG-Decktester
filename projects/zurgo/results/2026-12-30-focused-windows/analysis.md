# Zurgo B4 · Einzelne Einsatzentscheidungen

## Befunde

**Deflecting Swat:** Seed 5400000005, Zug 5. Ein gegnerischer Destroy
zielte auf Zurgo (Board Value 5.4). Swat wurde kostenlos gespielt und
leitete den Effekt auf eine gegnerische Kreatur um. Kurz danach traf ein
Exile-Wipe Zurgo und weitere Kreaturen. Das ist ein plausibler Schutz
gegen die erste Aktion. Der spätere Wipe war beim Einsatz nicht bekannt.
Ein zu früher Einsatz auf ein schwaches Ziel ist in diesem Fall nicht belegt.

Die Regel schützt Ziele ab Value 5 sowie den Commander. Sie vergleicht
den unmittelbaren Verlust kaum mit anderen Schutzoptionen oder dem
Wert des Aufhebens. Einen niedrig bewerteten Nichtcommander unter 5
sollte dieser Pfad bereits überspringen. Ein schwaches Ziel kann dennoch
überbewertet sein, wenn es bald ersetzbar ist.

**Pyroblast und Red Elemental Blast:** Seed 5400000003, Zug 4.
Beide Varianten stoppten separat einen Negate. Drei Mana waren verfügbar,
Rot war zahlbar. Seed 5400000032, Zug 7: drei Mana verfügbar, kein rotes
Mana. Beide Blasts blieben auf der Hand. Der Counter wurde nicht
gestoppt. Der Pilot kann hier mit den vorhandenen Quellen nicht zahlen.
Die Logs zeigen noch nicht, ob in einer früheren Entscheidung Rot
hätte reserviert werden sollen.

**Untimely Malfunction:** Seed 5400000037, Zug 6. Der Pilot zahlte
{1}{R}, um einen potenziellen Blocker mit Stärke 3 für den angreifenden 2/2
Elas zu sperren. Elas verursachte anschliessend 2 Schaden. Der Pilot
prüft vor dem Cast, ob ein legaler Blocker existiert. Er bewertet den
zusätzlichen Schaden, einen möglichen Tausch und den Wert des Aufhebens
kaum. Das ist ein plausibler Kandidat für übermässigen Verbrauch.
Ob der Gegner ohne Spell tatsächlich geblockt hätte, ist offen.

Im selben Seed scheiterten frühere Cast-Versuche in Zug 3 und 5 an
fehlendem Mana. Die Karte blieb auf der Hand. Seed 5400000036 zeigt
einen weiteren Einsatz gegen einen potenziellen Blocker mehrerer
Angreifer. Der Nutzen lässt sich aus dem anschliessenden Schaden allein
nicht kausal ableiten.

Seed 5400000017, Zug 4: Untimely leitete ein Exile auf Zurgo auf eine
gegnerische Kreatur um. Ein anderer Gegner zerstörte Zurgo später.
Die Umleitung war für den ersten Effekt wirksam.

## Nächste Schritte

1. Swat bei Nichtcommandern mit Value nahe 5 prüfen. Schutzwert und
   erwarteten Nutzen der Alternative beim Einsatz protokollieren.
2. Für beide Blasts rote Mana-Reservierung anhand der zum Entscheidungszeitpunkt
   sichtbaren Optionen untersuchen.
3. Untimely nur an relevanten Blockern testen. In den ausgewählten
   Zuständen Einsatz gegen Aufheben vergleichen, mit gleichen Seeds.
4. Erst nach dieser Prüfung die Entscheidungsregeln ändern und gezielt
   erneut testen.

## Methode

B4, 36-Länder-Referenz. Für die Blast-Fälle wurde jeweils Dolmen Gate
durch genau einen Blast ersetzt. Die Pilotregeln blieben unverändert.
Die Fälle wurden anhand früherer Fenster und einer kleinen zusätzlichen
Seed-Suche ausgewählt. Die Stichprobe ist gezielt ausgewählt und nicht
repräsentativ. Kein N300 und kein Stärkevergleich. Die Zustände enthalten
keine zukünftigen Draws. Die Fallprotokolle enthalten Entscheidungszustände
und ausgewählte Folgeereignisse.

Reproduktion der vollständigen ausgewählten Protokolle

```sh
python3 -m projects.zurgo.focused_window_cases /tmp/zurgo-cases.json
```
