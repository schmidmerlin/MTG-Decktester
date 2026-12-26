# Bestandsprüfung 2026-12-26

Geprüfter Commit: da1835091c10bba7c4cbd22522fe28f12d193bba (main).
Beim erneuten Abgleich unverändert. Drei Import-Commits, noch keine anschliessende Engine-Weiterentwicklung. Keine Engine- oder Deckänderungen in dieser Prüfung.

## Reproduktion und Ergebnisse

Lokale commitgebundene Kopie über die GitHub-Anbindung; Git-Clone scheiterte an der Zertifikatskonfiguration. Alle 108 Dateien gegen Git-Blob-Hashes geprüft; alle 107 Einträge des IMPORT_MANIFEST.json stimmen. Die lokale Kopie ist kein Git-Checkout.
Python 3.12.16, isolierte .venv, ausschliesslich Standardbibliothek, PYTHONHASHSEED=0.

Vom Repository-Root:
```sh
python3 -m venv .venv
(cd baseline_v06/Lab && PYTHONHASHSEED=0 ../../.venv/bin/python -m unittest -v)
(cd baseline_v06/engine && PYTHONHASHSEED=0 ../../.venv/bin/python -m unittest test_cards06 -v)
```

Ergebnis: 35 Lab-Tests und 4 Kartentests erfolgreich. Die Lab-Suite enthält kleine synthetische Replay-/Pod-Prüfungen; kein Aragorn-Evaluationslauf und keine umfangreiche Simulation gestartet.
Die Tests belegen bestehende Teilfunktionen, keine vollständige Regelkorrektheit.

Deckstruktur: 1 Commander, 99 Maindeckkarten, 4 Testboardkarten, keine aktiven Duplikate. Nach vollständigem Runner-Import sind alle aktiven Namen in den Kartendaten vorhanden. Vollständige Farbidentitätsprüfung über common.colors ist derzeit wegen fehlender color_identity-Felder in ergänzten Kartendaten nicht möglich (KeyError). Die reine Namensabdeckung ist kein Funktionsnachweis.

## Implementiert und durch vorhandene Tests teilweise abgesichert

- Gemeinsamer Combat-Kern, Commandersteuer, B3/B4-Profile, reproduzierbare Seeds und getrennte Outcomes.
- B4 Combo-Bereitschaft wächst und wird nach Störung zurückgesetzt; Tests für Reset/Rebuild vorhanden.
- Einzelne B4 Combo-Linien besitzen sichtbare Teile; keine vollständige Komponentenabdeckung.
- Board-Profil mit persistentem Assault/Sword und Aurelia-Combat; Entfernung und Sword-Verbindung teilweise getestet.
- Sichtbarer Under-pressure-Indikator sowie grundlegende Destroy-/Exile-/Bounce-/Phase-Unterscheidung.
- Kartentypen werden teilweise ergänzt; Aragorns Artefakt-/Verzauberungsremoval nutzt diese teilweise.

## Bestätigte Lücken

- B3 und B4 führen Rocks weiterhin als Zähler. Keine individuellen Mana-Artefakte.
- core.removal_legal leitet einen einzelnen Typ aus kind ab und verwendet die ergänzten card_types nicht. Mehrfachtypen sind damit nicht durchgängig wirksam.
- B4 begrenzt Antwortslots, aber nicht alle Entwicklungsaktionen durch ein gemeinsames endliches Kartenbudget.
- B3 Combo-Chancen hängen weiterhin vom absoluten Zug ab; erfolgreicher Counter/Removal setzt diesen Wachstumsanteil nicht zurück.
- Bounce ersetzt beim generischen Gegner eine Karte durch stock; dies bewahrt keine konkrete Kartenidentität. Phasing und die Pilot-Anbindung benötigen zusätzliche Prüfungen.
- Persistente Combat-Enabler sind nicht als allgemeines B3/B4-System vereinheitlicht.
- Artefakte/Verzauberungen existieren als Gear/Engine/Part, ihre Typisierung enthält Zufallsannahmen. Vollständige Integrationstests für Ausspielen, legales Entfernen und Folgen fehlen.
- run06.py lädt über aragorn_main.py weiterhin die historische Liste. Das neue Abschnittsformat und die Berichtsvorlagen sind noch nicht angeschlossen.
- Adeline hat Legacy-Code, aber keinen gezielten aktuellen Kartentest. Für Flare of Fortitude wurde kein expliziter Python-Handler gefunden; Kartendaten allein reichen nicht.
- Allgemeine Regeln und Aragorn-Entscheidungen sind noch durch eine lange Legacy-Vererbungskette verbunden.
- Historische 115/300 Siege gelten ausschliesslich für die alte Liste und Konfiguration.

## Historischer Vorschlag — durch Projektklärung ersetzt

Die folgenden Vorschläge dokumentieren den damaligen Plan und sind keine aktuellen Arbeitsanweisungen. Insbesondere die Pflicht zur unveränderten Baseline und zu einem parallelen Entwicklungspfad wurde aufgehoben. Aktuell gelten [PRINCIPLES.md](PRINCIPLES.md), [DECK_SWITCH.md](DECK_SWITCH.md) und [HANDOFF.md](HANDOFF.md). Die oben genannten Prüfergebnisse bleiben auf den geprüften Commit bezogen.

1. baseline_v06 unverändert erhalten. Aktiven Entwicklungspfad mit expliziter Trennung von Kern, wiederverwendbaren Kartenregeln, Gegnerparametern und Aragorn-Policy anlegen; zunächst gleiche Referenzfälle reproduzieren.
2. Gemeinsame Permanent-Identitäten, Mehrfachtypen, Zielprüfung und Zonenübergänge einführen; individuelle Manaquellen und ihre Entfernung in beiden Brackets absichern.
3. Endliches B4-Kartenbudget und sichtbare Combo-Komponenten ergänzen. Combo-Reset von verbleibenden Komponenten trennen; B3-Wachstumsreset ergänzen. Persistente Combat-Enabler gemeinsam abwickeln, bracketbezogene Raten beibehalten.
4. Aktuelles Deckformat anbinden; Adeline und Flare mit positiven und negativen Spielsituationen prüfen. Kartendatenvalidierung vervollständigen.
5. Erst danach aktuelle Aragorn-Liste gegen B4 evaluieren, maximal 300 Partien pro Variante. Auswahlgewichte 30/20/15/15/10/10, Sitzverteilung und Seeds dokumentieren/fixieren. B3 nur ergänzend für gemeinsame Funktionen. Keine Kartenwechsel.
6. Vollständigen Bericht gemäss REPORTING.md erzeugen, Outcomes und technische Abbrüche trennen, Register bewahren und HANDOFF aktualisieren.

Noch keine dieser Engine-Änderungen umgesetzt. Nächste Umsetzung erfolgt nach Besprechung mit dem Nutzer.
