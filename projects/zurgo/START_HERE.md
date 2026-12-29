# Zurgo · Einstieg

## Ziel und verbindlicher Umfang

Wende den bestehenden Python-Decktester auf das eingereichte Zurgo-Deck an.
Bestimme die dafür erforderliche Karten-, Interaktions- und Pilotlogik.
Nutze die vorhandenen B3/B4-Profile und die gemeinsame Spielschleife.
Erweitere die Engine nur, soweit dies die korrekte Bewertung dieses Decks
und des ausgewählten Kandidatenpools erfordert.

Eine vollständige Magic-Regelengine und vollständige gegnerische Decks
sind keine Voraussetzung. Abstraktionen müssen die für Zurgo relevanten
Wirkungen erhalten. Dokumentiere verbleibende Grenzen und mögliche
Verzerrungen. Bei wesentlichen ungeklärten Wirkungen bleibt die
Kartenbewertung gesperrt.

## Aktueller Stand

Lies [Projektgrundsätze](../../docs/PRINCIPLES.md),
[Entwicklung](../../docs/NEW_DECK_CHAT.md),
[Listenintegration](FULL_INTEGRATION.md) und
[Prüfstatus](RULES_RELEASE_STATUS.md). Die früheren Prüfberichte
[VALIDATION_REVIEW.md](VALIDATION_REVIEW.md) und die Kartenregister
bleiben als Nachweise ihres jeweiligen Stands erhalten.

Prüfe für die eingereichte Liste und gegebenenfalls den beauftragten Pool
Oracle-Bedingungen, Kosten, Ziele, Timing, Auslöser und Folgen im echten
Spielpfad. Teste relevante positive und negative Situationen sowie die
Pilotwahl gegen legale Alternativen. Prüfe insbesondere Mobilize,
Opfer und Abgangstrigger, zusätzliche Kämpfe, Kopien und Schutzfenster.

## Abschluss

Behebe nachgewiesene Verzerrungen gezielt und führe betroffene Tests sowie
Regressionen aus. Verwende B3/B4-Diagnosen zur Fehlersuche. Gib
Kartenbewertungen erst frei, wenn die für das Deck relevanten Fähigkeiten
und Entscheidungen nachgewiesen sind und der Preflight besteht. Dokumentiere
Grenzen und Nachweise. N300 nur auf gesonderten Auftrag. Deckliste und
historische Branches bleiben unverändert. Kein Wechsel zu Forge.
