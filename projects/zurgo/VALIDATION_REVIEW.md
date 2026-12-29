# Zurgo – Prüfung der bisherigen Implementierung

Stand 29.12.2026. Grundlage sind main bei c3b8337,
codex/zurgo-playable-path bei 2ab6ab9 und der unveränderte Altbranch
codex/zurgo-validation-20261229 bei d38dd97.

## Ergebnis und Grenze

Die bisherigen Komponenten wurden mit dem neuen Python-Pfad verglichen.
Die nutzbaren Teile laufen nun auf der Lab-Spielschleife mit echten
Permanents, Manaquellen und B3-/B4-Gegnern. Die separate Diagnose erlaubt
gezielte Funktionsnachweise. Das eingereichte Deck ist weiterhin gesperrt.
Es fehlen wesentliche Karten-, Timing- und Pilotfunktionen. Es gibt keine
belastbare Deckbewertung und keinen N300-Lauf.

[review_cards.csv](review_cards.csv) enthält alle 96 verschiedenen Karten,
den geprüften Umfang, die verbleibenden Lücken, den zugehörigen Test und
den Hash des geprüften Oracle-Texts samt Kosten, Typ und Werten. Bei
Mehrfachkarten werden auch die Gesichter geprüft. Der Testverweis kann
nur einen Teilnachweis, etwa das Wirken oder die Landseite, belegen.
Leere Testfelder stehen für offene Implementierungen. Scryfall wurde am
29.12.2026 für alle 96 Karten abgefragt. Die geprüften Felder stimmen
mit dem eingereichten Snapshot überein. Die Einträge verlinken auf die
jeweilige Karte. Für Mobilize gelten zusätzlich die
[offiziellen Release Notes](https://magic.wizards.com/en/news/feature/tarkir-dragonstorm-release-notes).

## Vergleich der alten Komponenten

| Bisherige Komponente | Entscheidung | Nachweis und Grenze |
| --- | --- | --- |
| validate_deck, audit_inputs, card_registry | Eingaben und Snapshot bewahrt. Neue unabhängige Prüfung der 96 Oracle-Hashes und Testverweise. | Deckprüfung und audit_review. Metadaten gelten weiterhin nicht als Regelabdeckung. |
| engine_support, conditional_land_rules | Reine Landregeln übernommen. An Lab-Pieces und deren Tap-Zustand angeschlossen. Keine globale Aktivierung von common oder sim. | Landtests, Fetch-/Shock- und Pool-Test. Channel, Surveil, Cycling, Exert und opponentische Landfarben bleiben teilweise offen. |
| sources, pay, cost_for | Quellenwahl und Zahlung an Lab angepasst. Farbanforderungen, generische Kosten, Commander-Steuer, vier Rocks, Treasure und relevante Schadenskosten. | Zahlungs-, Rock-, Steuer- und Treasure-Tests. Keine allgemeine Unterstützung für Hybrid-, Phyrexian- oder Convoke-Kosten. |
| game_path, reference_adapter | Separaten alten Spielpfad und globale Aktivierung verworfen. Neue Integration nutzt run_table und die Lab-Tabellen. | Zwei vollständige Diagnosepartien sowie Cast-Tests im eigenen Zug. Der alte Adapter war absichtlich gesperrt. |
| token_events.z_create, z_enter | Token-Daten und ausgewählte Eintrittseffekte auf Lab-Pieces angepasst. | Mondrak, Purphoros, General, Elas und Belladonna werden im Test ausgeführt. Vollständige Stapelreihenfolge und Ersatzereignisse fehlen. |
| token_events.z_leave | Vorherigen Zustand je einzelnem Verlassen ausgewertet. Zurgo, Elas, Plunderer und Mayhem angeschlossen. Phasing ist kein Verlassen. | Opfer-, Todes- und Mobilize-Tests. Gleichzeitige Ereignisse und vollständige letzte bekannte Informationen fehlen. |
| token_events.z_sacrifice | Kosten und Ergebnisse der brauchbaren Opfermöglichkeiten angepasst. | Varianten-Test für Altar, Bombardment, Seer, Soultrader und Ainok. Tower nur als Hilfsfunktion, Martyr und flexible Zielwahl fehlen. |
| token_events.z_recon, z_end_step | Angriffsstatus bis zum Ende des Kampfes erhalten. Opfer vor Reconnaissance und verzögerte Mobilize-Opfer im Endsegment. | Tatsächlicher Kampf mit Opfer und anschliessendem Enttappen, Mobilize-Test. Frühere Reaktionsfenster fehlen. |
| attack_events | Mobilize, Adeline, Ainok, Anim, Arabella und General/Myrel als Ereignisse auf der Lab-Angreiferliste. Isshin, Delney und Mardu-Windcrag beeinflussen die Auslöser. | Angriffs-, Multiplikator- und Token-Tests. Keine vollständige Unterstützung für Myriad, Battle cry, Kopien und zusätzliche Kämpfe. |
| policy | Feste alte Reihenfolge verworfen. Neue Auswahl prüft bezahlbare Kosten und Ziele und priorisiert frühe Rocks, Zurgo und bleibende Effekte. | Jede diagnostische Zauberkarte wird im echten Zug gewirkt und aufgelöst. Die Prioritäten sind heuristisch. Schutz, Zurückhalten von Mana und Auswahl von Instant-Fenstern fehlen. |
| alte Gegner und Combat | Unbewehrten Einzelgegner verworfen. B3/B4 behalten Angriff, Block, Antwort und Siegentscheidung. Zielwahl für B4 vom Gegnerplan getrennt. | Vollständige Diagnosepartien und Lab-Regression. B4-Zielwahl für Sitz 0 erforderte eine Korrektur wegen fehlendem plans[0]. Gegner bleiben abstrahiert. |
| alte Tests und Register | 34 alte Tests auf dem Altbranch erfolgreich ausgeführt. Register und Erfolgszahlen nicht als Nachweis des neuen Spielpfads übernommen. | Neue Tests prüfen Zustandsänderungen. pilot_validation.json bleibt ohne Vollfreigabe. |

Die einzige Änderung an der gemeinsamen Lab-Kampflogik ergänzt die
Targeting-Prüfung für Shroud und einen optionalen
prevent_unit_damage-Hook für Dolmen Gate. Ohne Hook bleibt die bisherige
Schadensberechnung bestehen. Der gemeinsame Lab-Testlauf ist erfolgreich.

## Ausführung und Nachweise

Vom Repository-Stamm aus:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest projects.zurgo.review_tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s projects/zurgo/playable_tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s baseline_v06/Lab -p 'test_*.py' -q
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.audit_review
PYTHONDONTWRITEBYTECODE=1 python3 projects/zurgo/validate_deck.py
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.review_adapter B3 --seed 710 --out /tmp/zurgo-review-b3.json
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.review_adapter B4 --seed 717 --out /tmp/zurgo-review-b4.json
```

Die Ausgabepfade müssen neu sein. Mit `--events` kann das vollständige
Ereignisprotokoll gespeichert werden. Die gespeicherten Zusammenfassungen
stehen unter [review_evidence](review_evidence/). Die künstliche
[Diagnoseliste](review_fixture.json) enthält Wiederholungen und ist kein
legales Commander-Deck. Sie dient ausschliesslich der Funktionsprüfung.
Die beiden Spiele endeten mit B3 in Runde 8 durch Kampfsieg des Piloten
und mit B4 in Runde 9 durch Kampfsieg eines Gegners. Diese Ergebnisse
sind keine Schätzung der Deckstärke.

Der Oracle-Abgleich kann mit `python3 -m projects.zurgo.audit_review --online`
erneut durchgeführt werden. Er benötigt Internetzugriff und fragt die
Karten nacheinander ab. Änderungen am Oracle führen zu einem Fehler und
müssen einzeln geprüft werden.

## Priorisierte verbleibende Arbeit

1. **Spielzustand und Reaktion.** Stapel und gezielte Antwortfenster,
   simultane Ereignisse, Triggerreihenfolge, letzte bekannte Informationen,
   Schutz und Phasing. Instant-Pilot mit offenem Mana, konkreten Zielen
   und legalen Kosten. Boros Charm, Flawless Maneuver, Clever Concealment,
   Teferi's Protection, Deflecting Swat und Untimely Malfunction zuerst.
2. **Kampf und Kopien.** Aurelia, Hero of Bladehold, Hammers of Moradin,
   Mardu Siegebreaker, Redoubled Stormsinger, Caesar und Endless Foot
   Assault. Zusätzliche Kämpfe, Kopien, Legendenregel, Myriad und
   verzögertes Exil in der tatsächlichen Kampfphase prüfen.
3. **Kartenvorteil und Opfer.** Skullclamp, Grim Hireling,
   Professional Face-Breaker, Yawgmoth, Sephiroth und Martyr's Cause.
   Mana und Nutzen aus Angriff, Opfern und Schutz gegeneinander abwägen.
   Auch aktivierte Fähigkeiten der bereits teilweise unterstützten
   Karten anbinden.
4. **Weitere Kartenregeln.** Ajani, Elspeth, Ocelot Pride, Firebender
   Ascension, Esper Sentinel, Charismatic Conqueror, Dollmaker's Shop /
   Porcelain Gallery, Grand Crescendo, Despark und Boros Charm.
   Landfähigkeiten und modale Karten ergänzen, einschliesslich
   gegnerischer Landfarben für Exotic Orchard.
5. **Vollständige Deckintegration.** Alle 100 Slots ohne Auslassen laden,
   Handabwurf, Modalwahl, Bibliothekssuche und Wiederaufbau prüfen.
   Jede Kartenfunktion mit positiven und negativen Tests und tatsächlicher
   Nutzung im Spielpfad belegen. Gegnerreaktionen und Pilotentscheidungen
   für B3/B4 getrennt prüfen. Erst danach den vollständigen
   pilot_validation- und Pool-Preflight freigeben.
6. **Weitere Tests erst nach Freigabe.** Die Diagnosegrenze anhand
   konkreter Spielentscheidungen erneut prüfen. N300 wurde für diesen
   Auftrag ausdrücklich nicht durchgeführt.
