# Zurgo · Einstieg

## Auftrag

Wende den bestehenden Python-Decktester auf das eingereichte Zurgo-Deck an.
Für den aktuellen Zurgo-Auftrag bleiben die gemeinsame Engine und die
B3/B4-Gegnerprofile unverändert. Implementiere neue Karten im Deckprojekt
mit den vorhandenen Schnittstellen und teste sie im Spielpfad. Lasse die
Karten in Diagnosen spielen. Prüfe danach beobachtete Fehlentscheidungen,
ungenutzte Fähigkeiten und mögliche Unterperformance anhand konkreter
Spielsituationen. Verfeinere bei Bedarf die eigene Zurgo-Pilotlogik und
wiederhole die betroffenen Tests. Dokumentiere Grenzen, die sich ohne
Engine- oder Gegneränderung nicht beheben lassen.

Lies [Listenintegration](FULL_INTEGRATION.md) und
[Prüfstatus](RULES_RELEASE_STATUS.md). Frühere Prüfberichte und Register
bleiben als historische Nachweise erhalten.

Implementiere neue Karten mit ihren relevanten Kosten, Bedingungen,
Zielen, Auslösern und Folgen. Prüfe positive und negative Fälle und ihre
Nutzung im tatsächlichen Spielpfad. Nutze gezielte Spielsituationen und
anschliessend B3/B4-Diagnosen, um das Verhalten des eigenen Piloten zu
beobachten. Analysiere erst danach, welche Karten durch seine Entscheidungen
zu wenig Nutzen erzielen. Passe die deckeigene Spielpolitik bei Bedarf an.

Erhalte Deckliste, Gegner, gemeinsame Engine und frühere Branches.
Kein Wechsel zu Forge. N300 nur auf gesonderten Auftrag.
