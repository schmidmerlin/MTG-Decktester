# Spielweise und B3-Prüfung

## Ergebnis

Die Liste bleibt unverändert. Der strategische Pilot erreichte im erneuten B3-Lauf 67 Siege, 229 Niederlagen und 4 Zuglimits. Die historische Referenz erreichte 52 Siege, 242 Niederlagen und 6 Limits. Unter den jeweils entschiedenen Partien sind das 22,64 % und 17,69 %. Die Läufe verwenden dieselben Seeds 920000–920299 und Sitzplätze. Nur 293 Paare sind beidseitig entschieden. Dort beträgt die Differenz +5,12 Prozentpunkte mit einem gepaarten Bootstrap-Intervall von +0,34 bis +9,90 Punkten. Die Pilotentwicklung nutzte einen Teil dieser Seeds. Die Schätzung ist deshalb explorativ. Zufallsverläufe können sich nach unterschiedlichen Aktionen trotz gleicher Seeds trennen.

## Strategie

| Phase | Plan | Typische Sequenz |
|---|---|---|
| Früh | Farbzugang und Mana sichern, Kartennachschub vorbereiten | Land und günstiger Rock, dann Jori En, Jeskai Ascendancy oder ein Wizard, der den Combat-Cast verbessert. Früher Kampfschaden ist meist zweitrangig. |
| Mitte | Gandalf mit mindestens einer sinnvollen Handoption und möglichst einem weiteren legendären Wizard einsetzen | Bei knappen Ressourcen zuerst Ramp oder eine Draw-Engine. Mit Gandalf zum Combat eine passende Karte halten und kostenlos wirken. Ein weiterer legendärer Wizard erhöht die Grenze um zwei, ein gewöhnlicher Wizard nicht. |
| Spät | Draw- und Kopierengine in Schaden umsetzen | Balmor oder Adeliz mit mehreren Spells und Jeskai Ascendancy verbinden. Veyran, Harmonic Prodigy und Roaming Throne erhöhen relevante Trigger. Niv-Mizzet, Vivi und Gandalf, Goblins' Bane liefern direkten Schaden. Interaktion für gegnerische Siegversuche aufheben. Counter brauchen ein legales Ziel. Exil-Removal kann einen einzelnen gefährlichen Angreifer stoppen. Schutz über Plaza of Heroes und Deflecting Swat bleibt situativ. |

Gandalf ist besonders wertvoll mit einem vorhandenen Spell und gegebenenfalls bezahlbarem Schutz und genügend Folgeressourcen. Bei leerer Hand oder fehlender passender Karte sind Mana, Draw und ein zusätzlicher Wizard oft zuerst sinnvoll. Vor dem Combat nach erreichbarem Manawert und tatsächlichen Zielen auswählen. Stock Up, Frantic Search und Distant Melody liefern Karten, Flame of Anor kann mit Wizard zwei Modi nutzen. Mizzix's Mastery braucht ein brauchbares Friedhofsziel. Boardwipes nur halten, wenn der erwartete Nutzen die eigenen Permanents überwiegt. Counter ohne legalen Spell auf dem Stapel sind keine freie Combat-Option.

## Überprüfung

Zwölf historische Partien wurden anhand von acht Niederlagen und vier Siegen erneut vollständig geloggt. Ergebnis und Rundenzahl stimmen mit der historischen Kohorte überein. Zwölf zusätzliche Seeds wurden für die kleine gepaarte Diagnose verwendet. Die 24 Paare ergaben 5 Wechsel von Niederlage zu Sieg, 5 von Sieg zu Niederlage, 2 gemeinsame Siege, 11 gemeinsame Niederlagen und ein gemeinsames Limit. Diese Stichprobe allein belegt keine Verbesserung. Die vollständigen Ereignisse und Entscheidungsalternativen für vier ausgewählte Seeds stehen für beide Piloten in `results/pilot_review/examples.jsonl`.

### Konkrete Situationen

- Seed 920005, alt: Gandalf in Zug 3 mit einer Reichweite von Manawert 2. Harmonized Crescendo und Raise the Palisade waren zu teuer. In Zug 4 wurde Izzet Signet vor Jeskai Ascendancy gespielt. Die neue Politik priorisierte in Zug 3 Izzet Signet und Jori En, in Zug 4 Ascendancy und in Zug 5 Gandalf. Beide Partien gingen verloren. Der frühe Commander allein löste die fehlende Spell-Option nicht.
- Seed 920007: Alt wurde Gandalf in Zug 3 vor Adeliz gespielt. Arcane Denial war beim Combat ohne Ziel. Neu kam Adeliz in Zug 3, danach Ramp und Gandalf in Zug 4. Flame of Anor wurde in Zug 5 gewählt. Die alte Partie endete mit einer Niederlage, die neue mit einem Sieg. Das ist ein Beispiel für eine Sequenz, kein isolierter Beweis für ihre Ursache.
- Seed 920000: Alt kam Gandalf in Zug 5 vor Veyran. Neu kam Veyran zuerst, danach Gandalf. Beide wählten Jeska's Will in Zug 5 und Stock Up in Zug 6. Beide verloren. Die Entscheidung hängt an der Engine und der erreichbaren Spell-Auswahl, nicht allein an der Anzahl der Wizards.

### Änderungen

- Die Hauptphase reserviert einen legalen, positiven Spell für Gandalfs Combat-Trigger. Nach dem Combat wird die Reserve wieder freigegeben.
- Ramp, Karten-Engines und Wizard-Payoffs erhalten kontextabhängige Prioritäten. Die Commander-Steuer und Gandalfs eigener zusätzlicher legendärer Wizard fliessen in die Bewertung ein.
- Zielgerichtetes Removal wird bei kleinen Zielen zurückgehalten. Der Pilot kann im Combat-Fenster eine bezahlbare Entfernung tatsächlich wirken. Ein deterministischer Test prüft die vollständige Reaktion auf einen Angreifer.
- Eigene Cast-Trigger werden so auf den Stapel gelegt, dass insbesondere Mana und Kartennachschub früh auflösen können. Die Auswahl nutzt nur sichtbare Informationen. Zusätzliche Kosten, Ziele und mögliche eigene Verluste bleiben relevant.

### Grenzen

Die Lab-Gegner geben nur abstrahierte Prioritätsfenster und Zielwerte vor. Schutz und Gegenzauber werden weiterhin überwiegend durch diese Fenster bestimmt. Eine allgemeine vollständige Stapel- oder Kampfplanung fehlt. Die neue Combat-Entfernung ist deterministisch geprüft, in der N300-Auswertung wurde jedoch kein eigener `response:combat`-Cast protokolliert. Ihr Beitrag zur beobachteten Differenz ist damit nicht belegt. Bei 1'685 Gandalf-Auflösungen wurden 684 Karten ausgewählt. Eine ausbleibende Auswahl kann an fehlenden legalen oder sinnvollen Optionen liegen. Es wurden keine Karten ersetzt. Testboard-Karten wurden nicht in der N300-Kohorte gespielt.

## Standardisierte nächste Schritte

1. **Review** bevorzugt. Die vier geloggten Paare und die Rollen von Mana, Engines und Interaktion prüfen. Bei offenen Fragen an Schutz oder Zeitfenstern gezielte kleine Diagnosepartien einsetzen. Eine unabhängige Bestätigung mit frischen Seeds wäre ein neuer Pilotvergleich und benötigt ein eigenes Budget.
2. **Full-pool Exploratory Swaps** erst nach Annahme der Spielweise. Die unveränderte Liste mit einem legalen Kandidatenpool und derselben Strategie als neue Referenz verwenden. Alle drei WR und Stichproben ausweisen.
3. **Sequential Swaps** erst bei konkreter Shortlist. Einzelne Ersetzungen gegen die jeweils akzeptierte Testreferenz paaren und die Kombination abschliessend frisch validieren. Keine Änderung an der aktiven Liste ohne Freigabe.
