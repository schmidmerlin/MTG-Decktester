# Gegnerprofile · Farben und Interaktionspools

## Status

Implementiertes Modell für die nächste Kalibrierung. Die Zahlen sind Zielbereiche für Karten in einer hypothetischen 99-Karten-Bibliothek. Sie sind keine gemessenen Bracket-Durchschnitte. Die Engine zieht pro Sitz einen endlichen Vorrat an Antworten. Frühere Simulationen bleiben historische Vergleichsdaten und dürfen nicht mit neuen Läufen gepoolt werden.

Die Beispiele sind Kartenpools zur Auswahl, keine vollständigen Decklisten. Ein Profil kann mehrere Farbvarianten haben. Farben und Archetyp werden vor der Partie gemeinsam gewählt und bleiben während der Partie fest. Die vorhandenen B3-/B4-Profilgewichte bleiben für den ersten Vergleich erhalten.

## Zählweise

**Spot** zählt primär gezieltes Removal gegen gegnerische Permanents, auch durch Kreaturen oder wiederholbare Permanents. **Wipe** zählt primär breite Board-Resets. **Counter** zählt primär Zauber, die gegnerische Zauber neutralisieren. Schutz, Stax und Friedhofshass separat behandeln. Bei multifunktionalen Karten eine Hauptkategorie vergeben und mögliche Nebenfunktionen separat markieren. Karten im Pool nur einmal in die Deckzahl aufnehmen. Null bedeutet eine zulässige Variante, keine Regel für die Farbe.

Die Bereiche sind Startannahmen. Die tatsächliche Mischung aus günstigen und teuren Antworten sowie die Zeitfenster beeinflussen ihren Einsatz. Eine Karte in der Bibliothek ist noch kein gespielter Zauber.

## B3

| Profil | Farbvariante / Beispiel | Spot | Wipe | Counter |
|---|---|---:|---:|---:|
| Aggro / Tokens | Naya (RGW), Jetmir | 5–8 | 1–3 | 0 |
| Stompy | Mono-G, Ghalta | 3–6 | 0–1 | 0 |
| Stompy | Gruul (RG), z. B. Xenagos | 4–7 | 1–2 | 0 |
| Control / langsame Combo | Esper (WUB), Alela | 7–11 | 3–5 | 3–6 |
| Voltron | Boros (RW), Wyleth | 5–8 | 1–2 | 0 |

### Kartenpools

- **Naya Aggro:** Swords to Plowshares, Path to Exile, Generous Gift, Beast Within, Chaos Warp, Abrade. Wipes wie Blasphemous Act, Austere Command oder Hour of Reckoning sind möglich. Eigene Tokens und asymmetrische Wipes bei Entscheidungen berücksichtigen.
- **Mono-G Stompy:** Beast Within, Ram Through, Kenrith's Transformation, Song of the Dryads, Kogla, the Titan Ape. Ram Through und Kogla benötigen geeignete Kreaturen beziehungsweise Ziele. Ezuri's Predation ist eine teure mögliche Ausnahme für einen Wipe. Keine regulären blauen Counter.
- **Gruul Stompy:** Beast Within, Chaos Warp, Abrade, Krosan Grip, Ram Through. Wipes wie Blasphemous Act oder Chain Reaction sind möglich, können aber das eigene Board treffen.
- **Esper Control / langsame Combo:** Swords to Plowshares, Path to Exile, Anguished Unmaking, Despark, Reality Shift, Infernal Grasp. Wipes wie Supreme Verdict, Wrath of God, Toxic Deluge, Farewell. Counter wie Counterspell, Arcane Denial, Dovin's Veto, Negate. Combo-Linien müssen zum Bracket und zur sichtbaren Vorbereitung passen.
- **Boros Voltron:** Swords to Plowshares, Path to Exile, Generous Gift, Abrade, Wear // Tear. Wipes wie Blasphemous Act oder Wrath of God. Schutz wie Boros Charm oder Gods Willing separat behandeln.

## B4

| Profil | Farbvariante / Beispiel | Spot | Wipe | Counter |
|---|---|---:|---:|---:|
| Board / go-wide | Boros (RW), Aurelia | 5–8 | 1–3 | 0 |
| Ramp / Big Mana | Gruul (RG), Xenagos | 4–7 | 1–2 | 0 |
| Artifacts | Izzet (UR), Saheeli, the Sun's Brilliance | 5–8 | 1–2 | 3–6 |
| Graveyard | Golgari (BG), Meren | 5–8 | 2–3 | 0 |
| Spells | Izzet (UR), Mizzix of the Izmagnus | 4–7 | 1–2 | 5–9 |
| Control | Esper (WUB), Y’shtola | 8–12 | 3–5 | 5–9 |

### Kartenpools

- **Boros Board:** Swords to Plowshares, Path to Exile, Generous Gift, Chaos Warp, Abrade. Aurelia, the Warleader, Sword of Feast and Famine und Aggravated Assault bilden das Extra-Combat-Profil. Wipes wie Blasphemous Act, Austere Command, Hour of Reckoning.
- **Gruul Ramp:** Beast Within, Chaos Warp, Abrade, Krosan Grip, Nature's Claim, Ram Through. Wipes wie Blasphemous Act und Chain Reaction. Für eine grüne Variante die roten Karten entfernen und die Wipe-Dichte senken.
- **Izzet Artifacts:** Abrade, Pongify, Reality Shift, Resculpt, Chaos Warp. Wipes wie Blasphemous Act und überladenes Vandalblast gegen gegnerische Artefakte. Counter wie Counterspell, Arcane Denial, Metallic Rebuke, An Offer You Can't Refuse, Mana Drain.
- **Golgari Graveyard:** Assassin's Trophy, Abrupt Decay, Putrefy, Beast Within, Baleful Mastery. Wipes wie Toxic Deluge, Damnation, Crux of Fate. Living Death ist ein separater Wiederbelebungs-/Reset-Effekt mit möglichem Vorteil für Gegner. Friedhofshass separat erfassen.
- **Izzet Spells:** Pongify, Rapid Hybridization, Reality Shift, Abrade, Chaos Warp. Wipes wie Blasphemous Act und Brotherhood's End. Counter wie Counterspell, Arcane Denial, Negate, An Offer You Can't Refuse, Mana Drain, Fierce Guardianship, Force of Negation. Kosten und alternative Kosten beachten.
- **Esper Control:** Swords to Plowshares, Path to Exile, Generous Gift, Fateful Absence, Resculpt, Anguished Unmaking. Wipes wie Supreme Verdict, Wrath of God, Toxic Deluge, Damnation. Counter wie Counterspell, Dovin’s Veto, Arcane Denial, Negate, An Offer You Can’t Refuse und Mana Drain. Y’shtola wird als 2/4 mit Vigilance für 1WUB dargestellt. Ihre ausgelösten Fähigkeiten sind noch nicht vollständig abgebildet.

## Varianten und Umsetzung

Die Beispiele zeigen mögliche Zuordnungen. Die tatsächlich verwendeten Vorlagen stehen in `baseline_v06/Lab/profile_answers.py`. Sie repräsentieren teilweise mehrere ähnliche Effekte und sind keine vollständigen Singleton-Decklisten. Die Farbvariante wird je Sitz und Seed einmal gewählt. Antwortpositionen werden ohne Zurücklegen aus 99 Positionen gezogen. Eine Antwort wird erst nach Erreichen ihrer Position verfügbar und nach Einsatz verbraucht. Kosten und Zieltypen werden geprüft. Der frühere globale B4-Fokus ist für die Interaktion nicht mehr massgeblich. Schutz erhält einen eigenen kleinen Vorrat. Die übrige Deckentwicklung bleibt abstrahiert. Kein Profil muss denselben Commander oder dieselben Karten in jeder Partie haben. Mono-G und Gruul werden für Stompy gleich häufig ausgewählt. Esper-Control erhält deutlich mehr Wipes als Ghalta. Zusätzliche Varianten wie Temur Ramp oder Dimir Graveyard wären möglich, sind aber noch nicht implementiert.

Jede ausgewählte Karte benötigt eine Position im endlichen Kartenbudget oder eine gleichwertige Stichprobenlogik ohne Zurücklegen. Ziehen, Mana, Timing, legale Ziele, Schutz und alternative Kosten bestimmen die Nutzung. Ein bereits gespielter Antwortslot darf nicht erneut frei verfügbar sein. Wiederverwendbare Permanents gesondert behandeln. Die übrigen Karten und die vollständige Manabasis sind hier noch nicht modelliert.

Grenzen: Die meisten Gegner nutzen weiterhin generisches Mana. Manche Effekte sind angenähert, etwa Chaos Warp, Token-Kompensation und selektive Wipes. Kampf- und Timingfenster sind vereinfacht. Die Zielbereiche wurden noch nicht anhand realer Partien validiert.

Die Implementierung wurde mit gezielten Tests und kurzen technischen Läufen geprüft. Es liegt noch keine neue belastbare B3-/B4-Kalibrierung vor. Vor einer neuen Kalibrierung zuerst wenige Spielsituationen prüfen. Danach B3/B4 mit unverändertem Aragorn, denselben Seeds und Sitzverteilungen getrennt testen. Gezielte Antworten, Counter und Wipes nach Verfügbarkeit und Einsatz auseinanderhalten. Keine feste Ziel-Winrate erzwingen und alte Ergebnisse nicht zusammenrechnen.

## Quellen und Grenzen

- [Ghalta · EDHREC](https://edhrec.com/commanders/ghalta-primal-hunger/power/average-deck) zeigt ein grünes Power-Profil.
- [Alela · EDHREC B3](https://edhrec.com/commanders/alela-artful-provocateur/bracket-3/unnatural/average-deck) und [Shorikai · B3](https://edhrec.com/commanders/shorikai-genesis-engine/bracket-3/discard/average-deck) zeigen unterschiedliche Kontrollansätze.
- [Saheeli · B4 Artifacts](https://edhrec.com/commanders/saheeli-the-suns-brilliance/bracket-4/artifacts/average-deck), [Meren · B3 Graveyard](https://edhrec.com/commanders/meren-of-clan-nel-toth/bracket-3/graveyard/average-deck) und [Mizzix · B3 Spells](https://edhrec.com/commanders/mizzix-of-the-izmagnus/bracket-3/spellslinger/average-deck) sind Beispiele für archetypspezifische Decks.
- [Wizards · Bracket-Update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026) beschreibt Bracket-Erwartungen. EDHREC-Durchschnittslisten sind aggregiert und die Bracket-Zuordnung kann automatisch erfolgen. Sie belegen keine tatsächlichen Cast-Raten oder die vorgeschlagenen Zahlenbereiche.

