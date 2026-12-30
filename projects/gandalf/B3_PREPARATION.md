# Gandalf, Party Guest – B3

## Stand vom 30.12.2026

Die eingereichte Liste enthält 103 Hauptkarten, 44 Sideboard-Karten und den Commander. Auf Wunsch wurden Expropriate, Aminatou's Augury, Call Forth the Tempest und Jeskai Revelation vorläufig aus dem Hauptdeck genommen. Blasphemous Act bleibt wegen seiner Reduktion pro Kreatur. Die vier Karten stehen unter Excluded. Die gekürzte Liste umfasst 99 + 1 Karten.

«Cadric, Soul Kindred» wurde als «Cadric, Soul Kindler» interpretiert. Diese Namenskorrektur ist eine Annahme. Alle 148 eingereichten Einträge wurden gegen den Scryfall-Oracle-Snapshot geprüft. Für die korrigierte Schreibweise ergeben sich keine unbekannten Karten, Verstösse gegen die Farbidentität oder Commander-Sperren. Die 44 Sideboard-Karten sind ausschliesslich Testboard-Kandidaten. Die vier Kürzungen bleiben separat erhalten.

## Deckstruktur

- 36 Länder und 3 modale Karten mit Landseite ergeben 39 potenzielle Landdrops. Die modalen Zauber stehen dann für ihren Zaubermodus nicht mehr zur Verfügung.
- 18 legendäre Wizards inklusive Gandalf, 22 Wizards insgesamt auf den Vorderseiten. Roaming Throne erhöht bei der Wahl Wizard die Wizard-Zahl, erhält dadurch allein aber keinen legendären Status.
- 26 Instant-/Sorcery-Vorderseiten, inklusive der drei modalen Landkarten. Gandalfs Reichweite beträgt beim alleinigen Gandalf Manawert 2. Jeder weitere legendäre Wizard erhöht sie um 2.
- Ramp: Sol Ring, Arcane Signet, Fellwar Stone, Izzet Signet, drei Talismane und Relic of Legends. Dazu kommen situative Quellen wie Jeska's Will, Storm-Kiln Artist und Three Tree City. Farbzugang bei Cavern und Plaza ist eingeschränkt. Opponentfarben für Fellwar Stone und Exotic Orchard sind im abstrakten Modell gesondert abzubilden.
- Kartenfluss: Archmage Emeritus, Archmage of Runes, Azami, Jori En, Niv-Mizzet, Distant Melody, Harmonized Crescendo, Stock Up und weitere Auswahl-/Zieheffekte. Die Kosten von Niv-Mizzet (UUURRR) verlangen gezielte Farbplanung.
- Interaktion: günstiges Exil und Counter, Flame of Anor, Blasphemous Act, Raise the Palisade und Urza's Ruinous Blast. Counter für den freien Combat-Cast benötigen einen legalen Spell auf dem Stapel.
- Siegwege: Kampfschaden durch Wizard-Verstärkung und Trample über Balmor, Adeliz und Jeskai Ascendancy; Kopien über Double Vision und Thousand-Year Storm; direkter Schaden über Gandalf, Goblins' Bane, Vivi und Niv-Mizzet. Diese Wege sind bislang qualitativ beschrieben, ihre Gewinnraten wurden nicht gemessen.

## B3-Einordnung

Nach dem offiziellen Update vom 14.12.2026 sind Mana Drain, Mystical Tutor und Jeska's Will Game Changers. Damit ist die Grenze von drei erreicht. Sol Ring ist laut Wizards ausgenommen. Die Einordnung betrifft die gekürzte Hauptliste. Bei Sideboard-Änderungen sind Game Changers, beabsichtigte Zweikarten-Kombos und Extra-Turn-Absicht erneut zu prüfen. Insbesondere mehrere zusätzliche Züge aus dem Testboard nicht ungeprüft kombinieren.

Quelle: https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026

## Geplanter Test nach bestandener vollständiger Freigabe

1. Vollständige Pilot- und Kartenprüfung für 100 aktive Karten und 44 Testboard-Kandidaten abschliessen. Gemeinsame Regeln wiederverwenden, Gegner und Core unverändert lassen.
2. Preflight und deterministische Regressionen wiederholen. B3-Pilot muss alle aktivierten Effekte und Zonen korrekt ausführen. Besonders Kosten, freie Zauber, Kopien, Trigger und Ziele prüfen.
3. 12 geloggte Diagnosepartien mit wechselnden Sitzplätzen und B3-Profilen durchführen. Entscheidungen zu Landwahl, Gandalf-Timing, freien Zaubern, Schutz, Zielen und Siegwegen prüfen. Bei Fehlern korrigieren und erneut prüfen.
4. Anschliessend den unveränderten B3-Referenzlauf mit maximal 300 Partien durchführen, sofern die Diagnose bestanden ist. Seeds, Sitzplätze, Modell- und Deck-Hash protokollieren. Siege, Niederlagen, Remis, Limits und Fehler getrennt ausweisen.
5. Für alle Karten WR Drawn, WR Played und WR Drawn bis Ende Zug 4 mit jeweiligem N sowie Gesamt-WR ausgeben. Tutorzugriff separat ausweisen. Bedingte WR sind keine kausalen Karteneffekte.

## Freigabestatus

**Gesperrt.** Es existiert nur ein gezielter Lab-Diagnosepfad. Er ist kein vollständiger Deckpilot. Es wurden keine statistischen Partien durchgeführt und keine Testfreigabe erteilt. `preflight_result.json` dokumentiert den blockierten Pool.

Offen sind insbesondere die vollständige Implementierung und Prüfung aller Permanents, Transformationsseiten, Aktivierungen, Zonenwechsel und sämtlicher Zauber samt Gegenaktionen. Der Diagnosepfad deckt nur ausgewählte Situationen ab. Für das Testboard fehlen die vollständigen Spielpfade ebenfalls. Gegnerfarben, vollständige Stack-Interaktion, Aufräum- und Extrazüge sind im Gandalf-Pfad nicht vollständig angebunden. Die vorhandenen Code-Referenzen in `implementation_inventory.csv` sind Suchhinweise und keine Funktionsnachweise.
