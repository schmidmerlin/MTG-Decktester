# Deck- und Kartenregister

projects/<deck>/deck.txt ist die menschenlesbare Quelle mit genau vier Abschnitten: [Commander], [Maindeck], [Testboard], [Excluded]. Aktive Zeilen: `1 Exakter Kartenname`. Commander ist separat, nie Teil der Bibliothek; Commandersteuer +2 pro vorherigem Wirken aus der Commandzone. Commander plus Maindeck erfüllen Deckgrösse/Singleton/Farbidentität des Formats. Das Testboard ist Kandidatenpool, kein Teil eines Spiels.

Ausgeschlossene Karten bleiben als strukturierte Kommentarzeilen unter [Excluded]:
`# OUT | 1 Card name | reason=zu schwach in definierter Kohorte | evidence=Run-ID/Bericht | date=YYYY-MM-DD`
Ein OUT wird nie still reaktiviert oder gelöscht. Ein späterer Retest erhält eine dokumentierte Statusänderung. Ausschluss wegen Leistung nur mit tatsächlichem Befund; ein Cut oder Testboard-Eintrag allein ist kein Leistungsnachweis.

card_registry.csv ist der vollständige auffindbare Katalog: card, zone, origin, status, evidence, reason. Zustände: active, excluded_performance, excluded_other, historical_unverified. Archivierte Karten behalten Ergebnisse und Herkunft. Registry und deck.txt bei jeder Änderung gemeinsam aktualisieren; jede neu getestete Karte vor dem Lauf registrieren, nie ersetzen oder löschen. Frühere historische Karten ausserhalb der aktuellen Liste bleiben zone=archive. Nicht alle übernommenen historischen Befunde sind weiterhin gültig.

Vor einem neuen Lauf aus den aktiven Abschnitten eine eigene flache Engine-Eingabe erzeugen und Liste/Hash protokollieren. Die alte v06-Engine liest dieses neue Format noch nicht. Ihre Anbindung darf im genehmigten Entwicklungsschritt angepasst werden; historische Ergebnisse behalten ihren ursprünglichen Eingabestand. Keine automatische Simulation beim Import.

Deckwechsel und Aufteilung von Kartenregeln, Deckprioritäten und Korrekturvermerken: [DECK_SWITCH.md](DECK_SWITCH.md). Massgebliche Grundsätze: [PRINCIPLES.md](PRINCIPLES.md).
