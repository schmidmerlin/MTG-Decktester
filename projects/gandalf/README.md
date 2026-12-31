# Gandalf, Party Guest

Aktive Liste ist **Legendary Aggro V1**, Jeskai B3. Sie enthält 99 Hauptkarten und den Commander. Die drei Game Changers sind Jeska’s Will, Mystical Tutor und Smothering Tithe. `deck_baseline.txt` und `roles_baseline.csv` bewahren die frühere Liste. Historische Ergebnisse bleiben ihren ursprünglichen Läufen zugeordnet.

## Implementierung

`v1_cards.py` ergänzt die bestehende deckeigene Spiellogik um neue Spells, Fähigkeiten und Combat-Entscheidungen. `mana.py` und `land_pilot.py` modellieren die Länder. `oracle.json` enthält den für alle 99 verschiedenen Namen aktualisierten Scryfall-Stand sowie historische Karten. Der doppelte Island-Slot wird als zwei physische Karten geführt.

## Prüfung

Vom Repository-Stamm aus

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s projects/gandalf/tests -q
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.preflight
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.run_b3 --diagnostic --games 12 --seed 941000 --out /tmp/gandalf_diag_new.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.run_b3 --games 300 --seed 920000 --out /tmp/gandalf_n300_new.jsonl
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.gandalf.archive_v1 /tmp/gandalf_n300_new.jsonl /tmp/gandalf_report
```

88 Tests bestanden. Der V1-Spielpfadtest prüft jeden ausgewählten Kartennamen einzeln. Zusätzliche Tests prüfen unter anderem Mana, Zusatzkosten, Transformieren, Kampftiming, Kopien und Auslöser. Der Preflight war erfolgreich.

## N300 gegen B3

Unter `results/v1_b3_n300/` liegen der vollständige Kartenbericht, die kompakten Partiedaten, drei vollständig geloggte Diagnosepartien und das Laufmanifest. 33 Siege, 264 Niederlagen und 3 Zuglimits ergeben 11,11 % WR der 297 entschiedenen Partien. Die früheren 22,64 % stammen aus einer anderen Liste und einem früheren Implementierungsstand. Daraus folgt kein isolierter Effekt einzelner Kartentausche.

## Grenzen

Gegner bleiben abstrakte B3-Profile. Beispielsweise sind gegnerische Landtypen und Farben bei Schutz und Islandwalk nur angenähert. Die Auswahl für gegnerische Zusatzkosten und das Wirken gegnerischer Spells ist abstrahiert. Niv-Mizzets Trigger auf gegnerische Instants und Sorceries sind nicht vollständig einzeln modelliert. Der Pilot wählt heuristisch, besonders bei Moduswahl, Timing und komplexen Stapeln. Spielpfadtests belegen keine vollständige Abdeckung aller Magic-Regeln. Bedingte Karten-WR sind keine kausalen Kartenbewertungen.
