# Zurgo – Prüfstatus

## Auftrag und Grenzen

Für den aktuellen Zurgo-Auftrag bleiben die gemeinsame Engine und die
B3/B4-Gegnerprofile unverändert. Implementiere neue Karten im Deckprojekt
mit den vorhandenen Schnittstellen und teste sie im Spielpfad. Lasse die
Karten in Diagnosen spielen. Prüfe danach beobachtete Fehlentscheidungen,
ungenutzte Fähigkeiten und mögliche Unterperformance anhand konkreter
Spielsituationen. Verfeinere bei Bedarf die eigene Zurgo-Pilotlogik und
wiederhole die betroffenen Tests. Dokumentiere Grenzen, die sich ohne
Engine- oder Gegneränderung nicht beheben lassen.

## Bisheriger Stand

Der Regelaudit dokumentiert 151 bestandene Tests und je zehn abgeschlossene
B3/B4-Diagnosen. Diese Zahlen belegen den damaligen Diagnosepfad.
`card_evaluation_ready` bleibt bis zur technischen Prüfung der
deckbezogenen Nachweise false. Es wurde kein N300 ausgeführt.

## Nächste Arbeit

1. Fehlende Kartenfunktionen im Zurgo-Projekt an die bestehenden
   Schnittstellen anbinden. Kosten, Bedingungen, Ziele und Folgen mit
   positiven und negativen Fällen im Spielpfad testen.
2. Karten tatsächlich spielen lassen. Diagnosen und gezielte Situationen
   auf Nutzung, verpasste Trigger, Manareserven, Schutz, Opfer, Ziele und
   zusätzliche Kämpfe prüfen.
3. Beobachtete Probleme auf Kartenlogik und Pilotentscheidungen zurückführen.
   Die Spielprioritäten des eigenen Decks gezielt verbessern und betroffene
   Tests sowie Diagnosen wiederholen.
4. Verbleibende Einschränkungen offen dokumentieren. Wenn eine Fähigkeit
   mit den vorhandenen Schnittstellen nicht korrekt abbildbar ist, den
   konkreten Fall melden. Keine Änderungen an Engine oder Gegnern vornehmen.

N300 erfordert einen gesonderten Auftrag.
