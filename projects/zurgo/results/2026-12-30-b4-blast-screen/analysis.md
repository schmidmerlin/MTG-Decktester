# Zurgo B4 · Pyroblast und Red Elemental Blast

36-Länder-Referenz, unveränderte Pilot- und Gegnerlogik nach den
Entscheidungskorrekturen. Je 300 Versuche pro Variante, gemeinsame Seeds
5300000000–5300000299, Sitzrotation. Jeder Kandidat ersetzt einzeln Dolmen
Gate. Die fünf früheren Kombinationen waren noch keine bestätigte neue
Referenz. Keine Änderung der eingereichten Liste.

| Kandidat | Siege / gültige Paare | Referenz | Δ pp | 95%-Intervall pp |
|---|---:|---:|---:|---:|
| Pyroblast | 61/298 | 63/298 | −0.67 | −2.28 bis +0.94 |
| Red Elemental Blast | 61/298 | 63/298 | −0.67 | −2.28 bis +0.94 |
| Blade Historian | 62/298 | 63/298 | −0.34 | −1.81 bis +1.14 |
| Ophiomancer | 64/299 | 63/299 | +0.33 | −1.40 bis +2.07 |
| Dawn's Truce | 61/299 | 63/299 | −0.67 | −2.28 bis +0.94 |
| Redirect Lightning | 60/298 | 63/298 | −1.01 | −2.48 bis +0.46 |

Die Intervalle sind gepaarte, unbereinigte Normalapproximationen. Alle
schliessen Null ein. Je Variante ein technisches Limit am selben Seed
(300 Permanents), teilweise zusätzlich ein Rundenlimit. Keine Fehler.
Die Paare werden je Vergleich separat gebildet.

## Kartenverhalten

| Karte | Drawn | Played | T4 |
|---|---:|---:|---:|
| Pyroblast | 15/51 | 0/1 | 6/30 |
| Red Elemental Blast | 15/51 | 0/1 | 6/30 |
| Blade Historian | 16/50 | 5/13 | 7/29 |
| Ophiomancer | 18/52 | 12/30 | 8/30 |
| Dawn's Truce | 15/52 | 4/15 | 5/30 |
| Redirect Lightning | 14/51 | 1/6 | 5/30 |

Die Blasts wurden je nur einmal gespielt. Der Pilot abstrahiert gegnerische
Spells und bietet die Blasts hauptsächlich gegen benannte blaue Counter
und gebundene blaue Permanents an. Gleiche Ergebnisse sind unter dieser
Abstraktion plausibel und belegen keine Gleichwertigkeit am realen Tisch.
Pyroblast darf auch ein nichtblaues Ziel wählen, ohne es zu zerstören oder
zu countern. Red Elemental Blast verlangt ein blaues Ziel. Die Simulation
liefert kaum Gelegenheiten, den praktischen Wert dieser Unterschiede zu
messen. Beide Varianten separat beibehalten oder verwerfen lässt sich aus
diesem Lauf nicht belastbar begründen.

Ophiomancer ist der einzige positive Kandidat in diesem Vergleich. Der
Unterschied ist klein und unsicher. Blade Historian bleibt als situative
Combat-Option interessant. Ein gezieltes Protokoll zu blauen gegnerischen
Zaubern, verfügbaren Antwortfenstern und tatsächlich verhinderten Effekten
wäre für die Blasts hilfreicher als ein weiterer unveränderter Lauf.

## Nachweise

run.json enthält Seeds, Deck- und Quellhashes. summary.json enthält die
Vergleiche und Kartenwerte. cards.csv fasst alle gültigen Beobachtungen
mit der jeweiligen Karte in der Startliste zusammen. Gleiche Seeds in
verschiedenen Varianten sind abhängig. Rohprotokolle werden lokal erzeugt
und sind nicht Teil des öffentlichen Berichts.

```sh
python3 -m projects.zurgo.run_b4_blast_screen --out /tmp/zurgo-blast-replay --workers 8
python3 -m projects.zurgo.report_b4_blast_screen /tmp/zurgo-blast-replay
```
