# Aragorn – Bestandsaufnahme nach Reset (2026-12-30)

## Auftrag und Referenz
- Aragorn, the Uniter: B4 Humans, Combat als Hauptsiegweg, Tempo, gezieltes Stax, Manaentwicklung, Kartenvorteil und thematische Finisher.
- V0 ist verbindlich. Alle früheren Leistungsbewertungen, Ranglisten und Empfehlungen sind verworfen. Historische Varianten bleiben Archivmaterial. Keine automatischen Änderungen.
- Geprüfter GitHub-Stand: main `b1b870eebf44005f4c78c98c436ddf3afeb13f59`. Die 99 Karten in projects/aragorn/deck.txt sind gegenüber dem Import `4f47a1c379` unverändert, dazu der separate Commander. Das Testboard wuchs von 4 auf 15 Karten. Historische Run-Bezeichnungen V0 sind laufbezogen; ihre Deckzusammensetzung vor jeder Verwendung explizit prüfen.
- Keine Simulationen oder Deckänderungen in dieser Bestandsaufnahme.

## Verwendbarkeit
- Alte Bewertungen und Entscheidungen sind für die neue Optimierung ungültig. Rohdaten, Seeds, Varianten, Ereignisse und Tests sind als technische Diagnosequellen nutzbar.
- Der Lauf 2026-12-29-b4-spellseeker-reversions-2000-09 enthält einen als V0 bezeichneten Vergleich und Varianten mit Chord bzw. Aragorn and Arwen. Er ist kein neuer Nachweis für eine Änderung. 2000 Spiele pro Variante liegen über dem heutigen Standardbudget.
- Frühere Mehrfachswaps zeigen bedingte Zusammenhänge, keine isolierten Karteneffekte. Historische Kohorten nur nach Prüfung von Deck, Modell, Gegnern, Pilot, Seedplan und Messdefinition vergleichen; keine Zusammenlegung ohne Kompatibilitätsnachweis.

## Technische Prüfung und offene Punkte
1. Der Adapter reference_adapter.py bindet den vorhandenen heuristischen Pilot an die Projektliste. pilot_validation.json ist leer. Gemeinsame Registrierung und relevante deterministische Tests vor neuen Kandidaten prüfen. Der Adapter bestätigt keine vollständige Regelabdeckung.
2. run_workflow.py plant standardmässig ohne Spiele und begrenzt feste Varianten auf 300. Die adaptive Exploration hat separate Block- und Gesamtbudgets. Vor Einsatz sicherstellen, dass die gewählte Eingabe wirklich V0 ist und alle geplanten Kandidaten geprüft sind.
3. Aragorn: Farbtrigger bei Cast und Kopiereffekte (Roaming Throne), Scry bei mehrfachen Triggern, Zielwahl für Rot/Grün sowie Kosten und Timing gezielt prüfen. sim.py zeigt vereinfachte Zielwahl; die U-Verarbeitung steht ausserhalb der Multiplikatorschleife. Prüfen, welche Overrides im tatsächlichen Pfad greifen.
4. draw_tracking.py erfasst Herkunft und Reihenfolge. Für T4 eigene Züge, behaltene Starthand und Tutor-vor-Draw-Fälle im echten Pfad prüfen. Played zählt auch gecounterte Spells und Länder. Remis bleiben im Nenner, Limits und Fehler getrennt ausschliessen. Commander ohne Drawn/T4.
5. Gegner und Interaktion sind abstrahiert. Positive und negative Szenarien für eigene Siegversuche, Interaktion, Ziellegalität und Folgen von Removal prüfen. Keine pauschale Gegneränderung. Historische Dokumentation nennt Näherungen bei Timing und Kampf.

## Priorisierter Plan
1. Referenz und Hash festhalten, bestehende deterministische Tests und Preflight für V0 ausführen. Gezielte Regel- und Pilotfälle ergänzen, falls nötig. Keine statistischen Partien vor Abschluss.
2. Kleine Diagnose mit gepaarten Seeds und rotierenden Sitzen, z.B. 12–24 Partien. Vollständige Logs auf Siegversuche, Interaktion, Cast-Trigger, Mana und Spielende prüfen.
3. Erst danach V0-B4-Baseline bis 300 Partien und kombinierte vollständige Kartenliste mit WR Drawn, Played, T4, N und Unsicherheit. Unvollständige Partien und Remis separat.
4. Nur bei konkreten offenen Fragen einzelne Kandidaten gegen einzelne V0-Slots gepaart bis 300 je Variante testen. Bei unklaren Ergebnissen keine Änderung empfehlen. Keine alten Ranglisten als Auswahlbeweis nutzen.
5. Entscheidungen, Modellstand, Testnachweise und offene Punkte hier fortschreiben. Aktive Deckliste bleibt bis zur Nutzerentscheidung unverändert.
