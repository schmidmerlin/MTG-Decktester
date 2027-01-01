# Sarkhan B3 – Prüfung schwacher Played-WR

## Datengrundlage

Die Entscheidung orientiert sich primär an Draw WR. Played WR dient zur
Diagnose von Spielentscheidungen und ist durch Spielsituationen verzerrt.
Die ursprünglichen 300 Seeds 970000–970299 wurden mit dem damaligen
Pilotstand (Commit c0aa704940514ca1e7ef12fe6564181ea02629b3) deterministisch
rekonstruiert. Alle Kartenwerte stimmen mit cards.csv überein. Es gab keine
neuen unabhängigen Stichproben. 297 Partien waren gültig, drei endeten am Limit.

| Karte | Draw WR | Played WR |
|---|---:|---:|
| Reflections of Littjara | 22,9 % (48) | 38,5 % (39) |
| Cyclonic Rift | 23,3 % (43) | 21,2 % (33) |
| Arcane Signet | 23,5 % (51) | 16,7 % (36) |
| Cori Mountain Monastery | 25,4 % (71) | 18,5 % (54) |
| Strix Serenade | 25,4 % (59) | 21,4 % (42) |
| Mystic Remora | 27,5 % (51) | 30,0 % (50) |
| Frostcliff Siege | 27,5 % (69) | 23,8 % (21) |
| Sea Gate Restoration | 28,6 % (63) | 26,1 % (46) |
| Blasphemous Act | 35,1 % (57) | 21,4 % (28) |
| Invasion of Tarkir | 32,3 % (62) | 25,0 % (40) |
| Thundering Falls | 32,4 % (68) | 26,0 % (50) |
| Haven of the Spirit Dragon | 35,9 % (64) | 26,4 % (53) |
| Vandalblast | 39,3 % (61) | 27,7 % (47) |

## Befunde und Änderungen

- Cyclonic Rift wurde in der Hauptphase nur bei gegnerischen Kreaturen
  angeboten, obwohl auch andere Nichtland-Permanents legale Ziele sind.
  Zudem erhielt die Karte eine pauschale Wipe-Bewertung. Die neue Auswahl
  berücksichtigt Nichtkreaturen und Overload und hält einzelne weniger
  dringliche Ziele für das Reaktionsfenster zurück. Im alten Lauf gab es
  30 Hauptphasen- und drei Reaktions-Casts.
- Strix Serenade konnte in abstrakten Kategorien auch Removal und Stax
  neutralisieren. Im rekonstruierten Lauf waren je zwei solche Antworten
  protokolliert. Die Auswahl ist nun auf die im Lab als legal abgebildeten
  Kategorien beschränkt. Abstrakte Gegnerkategorien bleiben eine Näherung.
- Cori Mountain Monastery aktivierte seine Fähigkeit vor der Hauptphasen-
  Entwicklung und band bei jeder möglichen Aktivierung vier Mana. Die
  Aktivierung erfolgt nun nach den verfügbaren Hauptphasen-Spells mit {3}{R}.
- Die beliebigen Ziele von Invasion und anderen Schadensauslösern waren
  auf Spieler beschränkt. Der Pilot kann nun eine legal erreichbare,
  relevante Kreatur töten und bevorzugt einen unmittelbar tödlichen
  Spielerangriff. Dies ist eine Heuristik für die Zielwahl.
- Für Arcane Signet ist die Manaquelle korrekt vorhanden. Unter den
  natürlich gezogenen Fällen waren 4/34 Partien mit Spielen gewonnen,
  8/17 ohne Spielen. Das belegt keinen negativen Karteneffekt.
- Blasphemous Act war in 6/28 gespielten Fällen erfolgreich. Der Pilot
  wirkt den Wipe bei höherem Board-Bedarf. Mit 35,1 % Draw WR bleibt die
  Karte vorerst erhalten. Entsprechendes gilt für Haven und Vandalblast.
- Reflections of Littjara hat die niedrigste Draw WR der Tabelle trotz
  38,5 % Played WR. Die Implementierung ist damit noch nicht als fehlerhaft
  nachgewiesen. Frostcliff Siege nutzt fest Temur; Jeskai wird nicht
  situationsabhängig gewählt. Thundering Falls legt bei wenig Mana teure
  Karten recht pauschal in den Friedhof. Beide Entscheidungen bleiben
  Beobachtungspunkte.

## Validierung und Grenzen

92 deterministische Sarkhan-Tests bestanden. Die Änderungen betreffen
den Pilotstand nach dem N300-Lauf. Die bisherigen WR bleiben dem alten
Stand zugeordnet. Es wurde kein neuer statistischer Test gestartet.
Die Tutorprüfung wurde zurückgestellt.

## Nächste Schritte

1. Geänderte Pilotentscheidungen bei einer ausdrücklich beauftragten
   Folgestichprobe prüfen.
2. Reflections of Littjara und die nach Draw WR schwachen Slots anhand
   konkreter Spielsituationen vertiefen.
3. Danach In-/Out-Pools nach Draw WR und Deckfunktion priorisieren.
