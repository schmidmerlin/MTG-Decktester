## Update · shared opponent typing and targeting

The shared prototype now represents opponent mana rocks as individual artifact permanents, preserves multiple card types for real pilot permanents, and checks removal against those types. Target selection considers public board pressure and card importance for every seat. The existing bracket probability settings are unchanged.

Noncreature trigger opportunities use the modeled action types. No additional cast-count tracking was introduced. Generic actions remain approximations. See [OPPONENT_MODEL.md](OPPONENT_MODEL.md). The change alters simulation behavior and fingerprints. Previous B3/B4 samples remain historical and cannot be pooled with new runs. Focused tests and small smoke checks passed. Calibration remains open.

# Übergabe und offene Arbeit

## Verbindliche Anweisungen

[PRINCIPLES.md](PRINCIPLES.md) regelt Perspektive und Entwicklung. [SWAP_TESTS.md](SWAP_TESTS.md) definiert Exploratory Swaps, Repeated Exploratory Swaps, Constrained Swaps, Sample Extension und Nutzerfreigaben. [REPORTING.md](REPORTING.md) gilt für die Ausgabe. [BRACKET_CONTRAST.md](BRACKET_CONTRAST.md) und [STRESS_TESTS.md](STRESS_TESTS.md) beschreiben die Zusatztests. Deckwechsel folgen [DECK_SWITCH.md](DECK_SWITCH.md).

## Stand

Aragorns aktuelle Liste wurde mit den heuristischen Adaptern gegen B3 und B4 getestet. Die letzten vergleichbaren Läufe enthalten je 300 Partien, B3 193 Siege und B4 123 Siege. Die Berichte stehen unter [Aragorn results](../projects/aragorn/results/README.md) und in den jeweiligen Ergebnisordnern. Keine neuen Kartenwechsel beschlossen. Bracket Contrast verwendet jetzt den absoluten Unterschied der separat standardisierten Effekte, je Drawn, Played und T4. Die früheren Summenberichte bleiben historische Ergebnisse.

Die Simulation ist ein Python-Prototyp. Die Berichte belegen keine vollständige Regelkorrektheit oder kalibrierte reale Winrate. 97 von 100 Karten erhalten im aktuellen Kontrast einen Rang, keine erreicht zugleich 100 Drawn und 40 T4 in beiden Brackets. Ergebnisse bleiben explorativ.

## Offene Arbeit in sinnvoller Reihenfolge

1. **Regel- und Gegneransatzpunkte prüfen.** Für persistente einzeln entfernbare Mana-Artefakte, gemeinsame Kartentypen einschliesslich Artefaktkreaturen und legale Ziele positive und negative Spielsituationen prüfen. Destroy, Exile, Bounce, Phase und Counter getrennt validieren. Tatsächliche Implementierung vor Änderungen prüfen.
2. **Combo und Combat prüfen.** Endliches B4-Kartenbudget, sichtbare angreifbare Komponenten, Reset der Bereitschaft nach erfolgreicher Störung und separat verbleibende Komponenten prüfen. Persistente Combat-Enabler in beiden Profilen prüfen, Bracket-Raten getrennt halten. Ausspielen und Entfernung von Artefakten und Verzauberungen samt späteren Folgen in B3 und B4 prüfen.
3. **Pilot und Wiederverwendbarkeit prüfen.** Adeline, Flare und relevante Sequenzen mit kleinen positiven und negativen Fällen prüfen. Die allgemeine Deckanbindung und die Trennung von Kartenregeln und Pilotprioritäten sind noch nicht vollständig validiert. Spezifische Korrekturen im Deckordner festhalten.
4. **Belastungen definieren.** Zuerst Combo Pressure sowie Removal und Board Wipes besprechen. Prüfen, ob Ereignisse und Wahrscheinlichkeiten für einen aussagekräftigen Vergleich bereits erfasst werden. Die Szenarien und ihre konkreten Raten sind noch nicht freigegeben. Nach gezielter Prüfung nur fehlende Ansatzpunkte ergänzen.
5. **Erst danach Stellschrauben kalibrieren.** Belastungen kontrolliert erhöhen, Referenz und Stress getrennt auswerten. Ursache hoher Testdeck-WR untersuchen, keine künstliche Ziel-WR erzwingen.

Vor Umsetzung eines Schritts Nutzen, Nebenwirkungen und konkreten Plan besprechen. Keine neuen Simulationen oder Deckoptimierung ohne Auftrag. Maximal 300 Partien je Variante, Sample Extension nach den ausdrücklich dokumentierten Regeln. Gegnerkalibrierung spielt den ganzen Pod; Aragorn-Tests enden bei dessen Ausscheiden. Gegner greifen nach Zustand an und nicht pauschal nur Aragorn.

## Archiv

Der v06-Import und seine historischen Befunde bleiben nachvollziehbar. Das Originalarchiv liegt in der ChatGPT Library. Rohlogs und virtuelle Umgebungen werden nicht eingecheckt. Historische Ergebnisse nicht mit neuen Versionen zusammenrechnen.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.
