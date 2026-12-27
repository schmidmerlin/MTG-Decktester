# Anweisung: Testdeck wechseln

Diese Anweisung beschreibt den verbindlichen Ablauf. Der Aragorn-Adapter liest projects/aragorn/deck.txt. Eine allgemeine automatische Deckumschaltung ist noch nicht validiert.

1. **Deck ausdrücklich auswählen.** projects/<deck>/deck.txt und card_registry.csv verwenden. Kein automatischer Wechsel aufgrund fremder Projektdateien oder Gesprächskontexte. Andere Deckordner unverändert lassen.
2. **Eingabe prüfen.** Commander, Maindeck, Testboard und Excluded gemäss DECK_FORMAT.md trennen. Deckgrösse, Duplikate, Farbidentität, Kartenmetadaten und vorhandene Regeln prüfen. Testboard nicht automatisch einmischen; fehlende Metadaten nicht still annehmen.
3. **Gemeinsame Kartenregeln laden.** Bestehende Implementierungen wiederverwenden. Fehlende Bedingungen, Kosten, Trigger und Effekte möglichst allgemein ergänzen. Gleiche Karten behalten beim Wechsel ihre Regeln.
4. **Deckkorrekturen festhalten.** Im Deckordner eine corrections.md führen oder eine vorhandene gleichwertige Datei nutzen. Pro relevantem Fall: Karte/Interaktion, Fehler oder Lücke, erwartetes Verhalten, offen/umgesetzt/geprüft, Verweis auf gemeinsame Implementierung und Test. Keine wiederverwendbaren Regelkopien im Deckordner anlegen.
5. **Spielweise auswählen.** Deckbezogene Prioritäten ebenfalls im Deckordner halten, beispielsweise in policy.md und dem zugehörigen Adapter: Mulligan, Sequenzen, Tutorziele, Manareserven, Angriffe und Siegwege. Nur notwendige Ausnahmen ergänzen. Kein Restzustand oder stiller Rückgriff auf Aragorn-Prioritäten.
6. **Gegner-Anbindung prüfen.** Können relevante Fähigkeiten dieses Decks gegen die abstrakten Gegner wirken? Beispiele: Manaentzug, Discard, Friedhofsinteraktion, Stax, Artefakt-/Verzauberungsremoval. Nur benötigte Lücken schliessen; allgemeine Verbesserungen gemeinsam nutzen. Gegner nicht auf eine gewünschte Winrate dieses Decks zuschneiden.
7. **Kleine Situationen validieren.** Neue oder korrigierte Mechaniken positiv und negativ prüfen; nachvollziehbare Pilotentscheidungen einschliessen. Relevante offene Fehler vor Bewertung beheben oder den Test klar als unvollständige Diagnose kennzeichnen.
8. **Laufbedingungen festlegen.** Deck, Pilot, Engine und Gegnerkonfiguration samt Version/Hash, Tischen, Sitzen, Seeds, Abbruchregel und Szenario dokumentieren. Zunächst Referenzbedingungen, später ausdrücklich gewählte Belastungsszenarien. Bestehenden Laufmechanismus verwenden statt zusätzliche Verwaltung einzuführen.
9. **Test und Bericht.** Maximal 300 Partien je Variante, keine stillen Kartenwechsel. REPORTING.md beachten; alle registrierten Karten auffindbar halten, Testboard ohne Einsatz ohne Messwerte. Ergebnisse anderer Decks/Versionen nicht ungeprüft zusammenführen.

Deckspezifischer Fundort einer Korrektur und allgemeiner Ort ihrer Implementierung sind bewusst verschieden: Der Deckordner erklärt den Befund; der gemeinsame Teil sorgt dafür, dass das nächste Deck dieselbe korrekte Regel nutzen kann.

Für spätere Variantenvergleiche gilt [SWAP_TESTS.md](SWAP_TESTS.md). Ein Deckwechsel löst keine automatische Optimierung aus.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.

## Shared rules and policy callbacks

The expanded spell, creature, search, permanent and utility rule modules live
in `baseline_v06/engine/expanded_*_rules.py`. Their installers accept
policy callbacks for choices such as tutor targets, X values, priority,
protection and mode selection. The Aragorn implementations live in
`projects/aragorn/aragorn_policy.py`. Historical import names remain as
compatibility adapters.

For another deck, reuse the shared mechanics and supply its own callbacks.
Verify the adapter and its active rules before running games. Some legacy
pilot behaviour and the testboard adapter still contain mixed responsibilities.

The legacy Galadriel/Selvala card handlers and testboard mechanics now
delegate strategic choices to the selected deck policy. The compatibility
modules retain the historical import names. Counterspell handling also takes
policy-supplied fallback preferences. Legacy game state and commander
assumptions still require adapter work for a second deck.
