# Zurgo B4 · Verhaltensprüfung

## Ergebnis

Pyroblast und Red Elemental Blast wurden jeweils in 51 Partien erreicht,
aber nur einmal gespielt. Der beobachtete Negate wurde in beiden Varianten
erfolgreich gestoppt. Die Simulation protokollierte pro Blast acht Aufrufe
mit blauem Counter und fehlendem Mana sowie sechs nachträglich weiterhin
erfolgreiche blaue Counter. Die Zähler stammen aus verschiedenen Hooks,
können sich überschneiden und sind keine unabhängigen Partien.

Die Farbe der fünf benannten Counter im Lab ist korrekt als blau erfasst.
Die gezielten Tests prüfen beide Blasts, nichtblaue Ziele, fehlendes Mana
und echte Commander-Casts. Pyroblast darf ein nichtblaues Ziel wählen,
bewirkt dort aber nichts. Red Elemental Blast verlangt ein blaues Ziel.
Die aktuelle Politik wartet überwiegend auf einen Counter gegen das eigene
Deck oder ein gebundenes blaues Permanent. Andere blaue Spells werden durch
die abstrakten Gegner nicht vollständig ausgespielt. Deshalb unterschätzt
dieser Test mögliche Einsatzfenster am realen Tisch. Die identische
Beobachtung belegt keine allgemeine Gleichwertigkeit.

## Weitere Karten

| Karte | Beobachtung | Einordnung |
|---|---|---|
| Deflecting Swat | 26 eigene Zielereignisse, 19 Casts | Auswahl beschränkt sich auf wertvolle Ziele und modellierte Umleitungen. Weitere Stack-Fenster fehlen. |
| Untimely Malfunction | 118 Combat-Fenster, 70 mit legalen Blockern, 24 Casts insgesamt | Fenster können sich wiederholen. Combat und Umleitung sind vorhanden, die Wahl zwischen Zielen und Modi bleibt heuristisch. |
| Mardu Siegebreaker | 19 Casts, 16 Verknüpfungen, 35 Angriffstrigger | Die korrigierte Zone wird genutzt. Die Zahl der Kopieraufrufe ist keine Zahl überlebender Tokens. |
| Yawgmoth | 35 Casts, 129 Opferkosten | Opferpfad aktiv. Die Bewertung von Lebenspunkten und Opferwert bleibt heuristisch. |
| Pitiless Plunderer | 28 Casts, 158 aufgelöste Trigger | Triggerpfad aktiv. Nutzen des erzeugten Mana für den nächsten Spielzug wurde nicht isoliert. |
| Isshin | 42 Casts | Keine eigene Triggerzahl. Daraus lässt sich der zusätzliche Effekt nicht quantifizieren. |
| Sephiroth | 52 Opferkosten | Transformation und Emblemwirkung in diesem Audit nicht vollständig separat erfasst. |

Die sechs weiteren Konfigurationen enthalten die beiden Blasts sowie Blade
Historian, Ophiomancer, Dawn's Truce und Redirect Lightning. Zusätzliche
Karten wurden einzeln für die Beobachtung anstelle von Dolmen Gate
eingesetzt. Das ist keine Empfehlung für einen Deckswap.

- Blade Historian: 93 angebotene Hauptphasenentscheidungen, 81 Mal übergangen,
  12 Casts. Vier Mana mit zwei roten und zwei weissen Symbolen können
  relevant sein. Prüfen, ob die Priorität vor einem profitablen Angriff
  angemessen ist.
- Ophiomancer: 109 Angebote, 76 Mal übergangen, 33 Casts und 55 aufgelöste
  Trigger. Die Snake-Bedingung wird geprüft. Nutzen hängt davon ab, wann
  die Snake geopfert wird.
- Dawn's Truce: 8 Casts. Schutz wird vor allem bei modellierten
  Removal-/Wipe-Fenstern angeboten. Keine umfassende Prüfung aller
  Gift-Entscheidungen.
- Redirect Lightning: 9 Casts. Die Pilotlogik beschränkt die Umleitung
  auf modellierte gezielte Effekte gegen wertvolle eigene Permanents.

## Methode und Grenzen

Je 300 Versuche für sieben Konfigurationen, Seeds 5400000000–5400000299,
B4, 36 Länder, Sitzrotation. Ein bis zwei Rundenlimits je Konfiguration.
Die unveränderte Referenz dient zur Prüfung der vorhandenen Karten.
Drei Referenzpartien lieferten mit und ohne Beobachter identische Ereignisse
und Ergebnisse. Die Beobachtung ändert keine Entscheidungen. Mehrfach
auftretende Fenster und Angebote sind Ereigniszahlen, keine unabhängigen
Partien. Die Stichprobe dient der Verhaltensdiagnose.

## Nächste Schritte

1. Für Blasts gezielte blaue und nichtblaue Spell-/Permanent-Fixtures sowie
   Mana- und Prioritätsfenster prüfen. Die vorhandenen Tests bestehen.
2. Für Blade Historian die Auswahl vor relevantem Combat untersuchen.
3. Für Ophiomancer und Yawgmoth Opferzeitpunkte und tatsächliche Folgeplays
   protokollieren. Für Pitiless den Einsatz der Treasures verfolgen.
4. Erst nach begründeten Pilotkorrekturen die betroffenen Verhaltenstests
   wiederholen. Ein weiterer Swap-Test ist aktuell nicht erforderlich.

Reproduktion
```sh
python3 -m unittest projects.zurgo.opponent_path_tests projects.zurgo.decision_regression_tests -q
python3 -m projects.zurgo.run_window_audit --out /tmp/zurgo-window-replay --workers 8
```
