# Gandalf B3 – Gesamtpool-Exploration

## Ergebnis

Die Exploration ist abgeschlossen. 3'835 Partien, 521 Varianten, 854 Siege,
2'958 Niederlagen und 23 Zuglimits. Die WR der entschiedenen Partien beträgt
22,40 %. Das ist die WR der wechselnden Explorationsvarianten, keine
Baseline-WR. Alle 91 Kandidaten erreichten mindestens 100 Drawn- und 40
T4-Beobachtungen. Der Bericht enthält alle 191 verschiedenen Karten
inklusive Commander. Die aktive Deckliste blieb unverändert.

Der standardisierte Bericht liegt unter results/pool_b3_exploration/standard_report/report.html,
die vollständigen Werte samt N, Siegen, Wilson-Intervallen und Rängen in
cards.csv. Manifest und Partiedaten erlauben eine unabhängige Prüfung.

## Pool und Grenzen

Originalhauptdeck und Commander, 44 ursprüngliche Sideboard-Karten und 50
weitere Namen aus der fremden Referenz wurden geprüft. Chrome Mox, Lion's
Eye Diamond und Mox Amber sind als permanentes schnelles Mana für B3
ausgeschlossen. 91 Kandidaten wurden exploriert. Die 18 später genannten
Vorschläge bleiben separat für zukünftige Tests vorgemerkt.

154 Regressionstests bestanden. Der Pool-Preflight prüfte die registrierten
Tests aller 91 Kandidaten und der Basisliste. Die Tests decken ausgewählte
relevante Spielpfade ab. Sie beweisen keine vollständige Oracle-Abdeckung.
Gegner, deren Kartenressourcen und Prioritätsfenster bleiben abstrahiert.
Besonders Wahlentscheidungen gegnerischer Spieler sind angenähert.

## Ablauf

Pro Variante wurden zehn Karten getauscht. Nach durchschnittlich zwei
beobachteten Drawn je eingehender Karte wurde die nächste Variante erzeugt,
spätestens nach 300 Partien. Die Exploration stoppte bei erreichter
Abdeckung aller Kandidaten. Die Obergrenze lag bei 5'000 Partien.

Nach 2'891 Partien scheiterte die ursprüngliche Auswahl bei einer
unzulässigen Kombination. 397 abgeschlossene Blöcke wurden anhand des
deterministischen ursprünglichen Auswahlverfahrens und der gespeicherten
Partiedaten rekonstruiert. Die vorhandenen Spiele wurden nicht wiederholt.
Ab Block 397 verwendete der Lauf die korrigierte Auswahl. Beide Verfahren
halten die B3-Grenzen ein. select_legacy bewahrt die ursprüngliche Auswahl.
Die Änderung kann die Verteilung der Mitkarten beeinflussen.

## Interpretation

Drawn, Played und T4 zählen je Karte höchstens einmal pro Partie.
Fetch-Zugriffe zählen bei Ländern zu Drawn und T4, gefetchte Länder auch
zu Played. Zuglimits bleiben aus den WR-Nennern ausgeschlossen. Die
Auswahl ist nicht nach Siegen gesteuert. Bedingte WR sind durch Mitkarten,
Spieldauer und Spielentscheidungen beeinflusst. Sie messen keine isolierten
Tauscheffekte. Vor einer Deckänderung sind gezielte gepaarte Swap-Tests sinnvoll.

## Prüfung und Reproduktion

    python3 -m projects.gandalf.run_pool
    python3 -m unittest discover -s projects/gandalf/tests -q
    python3 -m projects.gandalf.verify_pool_results projects/gandalf/results/pool_b3_exploration

Ein neuer Lauf würde eine andere, korrigierte Auswahl verwenden. Die
gespeicherten Blocklisten und Seeds sind für die genaue Rekonstruktion
massgeblich. Die Ergebnisprüfung bestätigte alle Zähler und die Legalität
aller 521 Varianten.

## Subsequent qualification

The user-directed filtered candidate pool and development-first pilot are documented in [POOL_QUALIFICATION.md](POOL_QUALIFICATION.md). The results above remain the historical exploration cohort.
