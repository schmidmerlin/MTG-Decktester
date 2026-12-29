# Zurgo – Prüfung des vollständigen Listenpfads

Der neue Pfad lädt die unveränderten 100 eingereichten Slots in die Python-Lab-Engine. Die begrenzte Diagnose ist abgeschlossen. Eine Freigabe für belastbare Kartenbewertungen oder N300 wurde nicht erteilt. Die Diagnose prüft Spielabläufe unter den bestehenden abstrakten Gegnerprofilen.

## Ausgangspunkt und Abgrenzung

- Basis ist `codex/zurgo-validation-review-20261229` bei `ccc99fba3f2ab710ff88bc5926fbac7f6607c0f6`.
- Die eingereichte `deck.txt`, der Oracle-Snapshot und die alten Branches bleiben unverändert.
- Der Online-Abgleich mit Scryfall prüfte 96 verschiedene Karten. `audit_review --online` benötigt Internetzugriff. Der lokale Abgleich prüft den gespeicherten Stand.
- Der neue `FullPilot` verwendet die vorhandenen B3/B4-Tabellen und deren Kampf- und Spielschleife. Forge und weitere Simulatoren werden nicht verwendet.
- Die alten Fixture- und Review-Pfade bleiben als historische Vergleichstests erhalten. Ihre Register gelten nicht als Nachweis für den vollständigen Listenpfad.

## Übernahme und Anpassung

| Komponente | Entscheidung und Nachweis |
| --- | --- |
| Gemeinsame Lab-Regeln | Mana-, Kampf- und Profilgrundlage übernommen. Optionale Hooks für simultane Abgänge, Schadensverhinderung und das Fenster vor Blockern ergänzt. Lab-Regressionstests prüfen den bisherigen Pfad. |
| Frühere Zurgo-Logik | Mobilize, Abgangstrigger, Manaquellen, Opfer, Angriffstrigger und Schutzentscheidungen in den neuen Pfad übernommen und angepasst. Die alte Mobilize- und Abgangslogik des Fixture-Piloten wird im neuen Pfad umgangen, damit sie nicht doppelt auslöst. |
| Ereignisse und Kopien | Abgänge werden als Gruppe mit vorherigem Brettzustand erfasst. Legendäre Kopien, ausgelöste Fähigkeiten und zusätzliche Kämpfe laufen über denselben Spielzustand. Angreifend wird bis zum Kampfende verfolgt. |
| Karten und Modale | Kartenwerte stammen aus dem Snapshot. Zusätzliche Fähigkeiten für Transformationen, Loyalität, Räume, Squad, Firebending, Proliferation, Ausrüstung und Landaktionen wurden angebunden. |
| Pilot | Zahlt tatsächliche Manakosten und Commander-Steuer, wählt Länder und Ziele, hält bei Bedarf Antworten offen und nutzt Schutz, Opfer und zusätzliche Kämpfe. Postcombat-Aktionen und Abwurf verwenden den tatsächlichen Handzustand. |
| Gegner | Bestehende B3/B4-Profile bleiben die Grundlage. Pilotantworten verwenden vorhandene Handkarten und Mana. Die abstrakten gegnerischen Permanents haben angenäherte Manawerte. Exotic Orchard nutzt ausdrücklich angenommene Profilfarben und die modellierte Landzahl. |
| Verworfen | Die alte pauschale Mobilize- und Abgangsbehandlung im Fixture-Piloten wird für diesen Pfad nicht ausgeführt. Reine Registereinträge und frühere Stärkeaussagen gelten nicht als Funktionsnachweis. |

Die [Kartenprüfung](full_card_review.csv) enthält alle 96 verschiedenen eingereichten Karten, die zugehörigen Komponenten, gezielte Tests und die beobachteten Ausspiel-, Land- und Triggerzahlen der Diagnose. Eine Null bedeutet fehlende Beobachtung in diesen 20 Spielen. Sie beweist weder fehlende Unterstützung noch vollständige korrekte Regelabdeckung. Der generische Ausspieltest ergänzt die gezielten Tests.

## Nachweise

Die Diagnose führt vor jedem Lauf die lokale Vorprüfung und alle unten genannten Testgruppen aus. Der Deck-Hash wird geprüft. Die Diagnose ist auf zehn Spiele pro Profil begrenzt. Sie prüft die ausgeglichenen Stapelprotokolle und bricht bei einem technischen Rundenlimit ab.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.full_preflight
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.full_diagnostics --out /tmp/zurgo-diagnostics-neu.json
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.build_full_register
```

Der Ausgabepfad der Diagnose muss neu sein. Der Registergenerator verwendet die eingecheckte Evidenzdatei. Für einen neuen Lauf kann deren Inhalt nach Prüfung gezielt ersetzt werden.

| Prüfung | Ergebnis |
| --- | --- |
| Vollständiger Listenpfad, Interaktionen und bisheriger Review | 86 Tests bestanden |
| Bisheriger spielbarer Fixture-Pfad | 7 Tests bestanden |
| Gemeinsame Lab-Engine | 52 Tests bestanden |
| Lokale Oracle-Prüfung | 96 Karten |
| B3-Diagnose | 10 beendet, 5 Siege und 5 Niederlagen |
| B4-Diagnose | 10 beendet, 2 Siege und 8 Niederlagen |
| N300 | Nicht ausgeführt |

Die [Diagnoseevidenz](full_diagnostic_evidence.json) enthält Seeds, Sitzpositionen, Ergebnisse sowie Ereignis-, Karten- und Triggerzahlen je Partie. Diese kleinen Stichproben dienen der Fehlersuche. Siegquoten sind daraus nicht belastbar ableitbar.

## Historischer Prüfstand

Der aktuelle Auftrag verwendet die bestehende Engine und unveränderte
Gegnerprofile. Neue Karten und die eigene Pilotlogik werden im Zurgo-Projekt
bearbeitet. Siehe [aktuellen Prüfstatus](RULES_RELEASE_STATUS.md).

Die folgende Liste beschreibt die damaligen offenen Punkte. Für die
aktuelle Entscheidung, welche Ergänzungen erforderlich sind, gilt
[RULES_RELEASE_STATUS.md](RULES_RELEASE_STATUS.md). Allgemeine
Regelimplementierungen sind nur bei relevanter Wirkung auf das Testdeck nötig.

## Verbleibende Unterstützung nach damaliger Priorität

1. **Regelgenauigkeit der Reaktionen.** Der lokale Stapel und die Triggerwarteschlange bilden die verwendeten Antwortpfade ab. Es fehlen vollständige Prioritätsrunden, frei wählbare Triggerreihenfolgen und alle gegnerischen Fähigkeiten und Zieländerungen. Besonders Mehrfachziele und sich überlagernde Ersatzeffekte brauchen weitere Zustandsfälle.
2. **Gegnerische Permanents und Kampfziele.** Die Profile besitzen keine vollständigen Decklisten. Manawerte, Farben und Ressourcen werden teilweise angenähert. Gegnerische Angriffe auf eigene Planeswalker und sämtliche alternativen Kampfziele sind im Lab-Modell unvollständig.
3. **Zonen und Sonderfälle.** Bibliothek, Abwurf und einzelne Exil- beziehungsweise Rückkehrpfade werden gezielt geführt. Eine allgemeine Friedhofs- und Exilverwaltung mit allen Wechselwirkungen fehlt. Länger verkettete Kopier-, Transformations- und Opferfolgen benötigen weitere gezielte Prüfungen.
4. **Pilotentscheidungen.** Ziele, Schutzfenster, Opfer und Manareserven folgen nachvollziehbaren Heuristiken. Es fehlen systematische Vergleiche aller legalen Alternativen und eine vollständige Prüfung jedes Modus in jeder Spielsituation.
5. **Kartennutzung im realen Ablauf.** Einige Karten wurden in den begrenzten Diagnosen nicht gezogen oder nicht eingesetzt. Die CSV weist diese Fälle aus. Die vorhandenen Tests decken Teile davon gezielt ab. Für die Freigabe sind relevante Fähigkeiten im tatsächlichen Spielpfad nachzuweisen. Fehlende Beobachtungen in Zufallspartien lassen sich durch gezielte Spielsituationen prüfen.

## Grenzen der Abnahme

Die Vorprüfung und die 20 beendeten Spiele belegen den ausführbaren Diagnosepfad. Sie bestätigen keine vollständige Umsetzung aller Magic-Regeln. `card_evaluation_ready` bleibt deshalb falsch. Vor einer Freigabe müssen die verbleibenden Punkte anhand konkreter Spielzustände geprüft und die offenen Fälle geschlossen werden. Es gab keinen technischen Abbruch der abschliessenden Diagnose. Ein N300-Lauf ist weiterhin ausgeschlossen.
