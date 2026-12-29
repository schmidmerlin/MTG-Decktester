# Zurgo – Auftrag 0 und 1

## Auftrag 0

Ausgangspunkt ist main bei c3b83373ff9c251e2a489d4ef9d8dbd12b515add.
Gelesen wurden START_HERE, AGENTS, PRINCIPLES, NEW_DECK_CHAT, WORKFLOW,
POOL_WORKFLOW, der Aragorn-Referenzadapter sowie die eingereichte Liste,
ihr Oracle-Snapshot und INSIGHTS. Die frühere Zurgo-Entwicklung wurde
nicht herangezogen.

Der bestehende Aragorn-Referenzadapter prüft die unveränderte Liste und
delegiert an den installierten Aragorn-Piloten. Dessen Ablauf führt über
run_accepted_exploratory und run_combined_exploratory zum Legacy-Runner,
zur Bridge und zum synchronisierten Spielzustand. Die Bridge verwendet
die B3-/B4-Gegnermodelle aus der Python-Lab-Engine. Der Legacy-Pilot
enthält zahlreiche Aragorn-spezifische Regeln und ist kein universeller
Deckpilot. Für diesen separaten Pfad wird deshalb die bereits vorhandene
gemeinsame Lab-Spielschleife (core.Table, b3.Table, b4.High) verwendet.
Sie stellt Ressourcen, Ziele, Blocker, Kampfschaden, gegnerische Aktionen
und Spielende bereit. Der Ablauf führt von Fixture-Slots über Öffnungshand,
Landdrop und Bezahlung zu Permanents, Kampf, gegnerischen Zügen und
Pod-Ergebnis. Es wird keine Forge-Engine verwendet.

Zurgo verlangt zusätzlich Mobilize, den Zeitpunkt des Verlassens und den
Angriffsstatus eines Tokens. INSIGHTS beschreibt ausserdem Opfermöglichkeiten,
Ersatz- und Verdopplungseffekte sowie weitere Karteninteraktionen. Diese
gehören zur späteren Kartenimplementierung. Die generischen Lab-Mana-
zähler allein prüfen keine Farbkosten. Der Adapter führt daher für den
Fixture-Piloten einzelne Basics und deren Tap-Zustand.

## Auftrag 1

- `playable_adapter.py` verbindet den Zurgo-Piloten mit beiden vorhandenen
  Gegnerprofilen. Der Commander bleibt ausserhalb der Bibliothek und
  bezahlt beim erneuten Wirken die generischen Mehrkosten.
- `playable_fixture.json` enthält 99 Bibliotheksslots plus Zurgo.
  Es ist ein künstliches Diagnose-Fixture mit mehrfachen Exemplaren von
  Nichtstandard-Basics und Kreaturen. Die Kreaturenwiederholungen sind
  für reproduzierbare Kampfzustände gewählt und ergeben kein legales
  Commander-Deck. Verwendet werden nur Basics, einfache Kreaturen mit
  gegebenenfalls Haste, Flying und Vigilance sowie Zurgo. Die
  eingereichte Liste bleibt unverändert.
- Mobilize erzeugt beim Angriff einen getappten, angreifenden Token.
  Der verzögerte Opfervorgang erfolgt am Ende des eigenen Zuges. Beim
  Verlassen während des Kampfes wird gezogen, nach dem Kampf verlieren
  die Gegner je ein Leben, sofern Zurgo noch im Spiel ist. Phasing gilt
  nicht als Verlassen. Die Wahl des gleichen Verteidigers ist eine
  Fixture-Vereinfachung.
- Die vorhandene Engine löst Ereignisse vereinfacht sofort auf. Ein
  vollständiger Stapel, simultane Todesfälle mit Last Known Information,
  sämtliche Sonderfälle der Kampfregeln und die übrigen Karten des
  eingereichten Decks sind nicht abgedeckt. Die vorhandenen
  Gegnermodelle sind abstrahiert. Das Fixture erlaubt keine Bewertung
  der Stärke des eingereichten Decks.

### Prüfung

Vom Repository-Stamm aus

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s projects/zurgo/playable_tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.playable_adapter B3 --seed 710 --out /tmp/zurgo-b3-new.json
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.playable_adapter B4 --seed 717 --out /tmp/zurgo-b4-new.json
python3 projects/zurgo/validate_deck.py
```

Ausgabedateien werden nur neu angelegt. Die gespeicherten vollständigen
Ereignisprotokolle liegen in `playable_evidence/`. Die sieben fokussierten
Tests bestehen. B3 mit Seed 710 endet in Runde 10 durch Kampf, B4 mit Seed
717 in Runde 12 durch Kampf. Beide Protokolle enthalten Ausspielen,
Mobilize, Blocker, Schaden und gegnerische Antworten. B4 enthält auch
einen erneuten Zurgo-Cast für fünf Mana. Dies sind Funktionsnachweise
für die ausgewählten Seeds. Keine Stichprobenauswertung wurde gestartet.

Die nächste beauftragte Stufe prüft frühere Implementierungen und
anschliessend die tatsächlich eingereichten Karten samt Pilotentscheidungen.
Bis dahin keine Freigabe für das vollständige Deck.
