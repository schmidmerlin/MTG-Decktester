# Zurgo integration corrections

Record new findings here with expected behaviour, shared implementation and
executable test references. The previous standalone prototype remains on
codex/zurgo-integration for selective review. Its results do not establish
readiness for simulation.

## Scope correction

Für den aktuellen Zurgo-Auftrag bleiben die gemeinsame Engine und die
B3/B4-Gegnerprofile unverändert. Implementiere neue Karten im Deckprojekt
mit den vorhandenen Schnittstellen und teste sie im Spielpfad. Lasse die
Karten in Diagnosen spielen. Prüfe danach beobachtete Fehlentscheidungen,
ungenutzte Fähigkeiten und mögliche Unterperformance anhand konkreter
Spielsituationen. Verfeinere bei Bedarf die eigene Zurgo-Pilotlogik und
wiederhole die betroffenen Tests. Dokumentiere Grenzen, die sich ohne
Engine- oder Gegneränderung nicht beheben lassen.

Earlier blanket requirements for general priority rounds, zone management
and opponent expansion are superseded. Keep historical evidence linked
to the version that produced it.
