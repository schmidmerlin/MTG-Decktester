# Gandalf, Party Guest

Aktiv ist wieder die ursprüngliche Jeskai-B3-Liste mit 99 Hauptkarten und Commander. Die verworfene Legendary-Aggro-V1 bleibt in `deck_v1_legendary_aggro.txt` erhalten. Der vollständige historische Testboard-Stand liegt in `deck_baseline.txt`. Der aktive Lauf nutzt kein Testboard.

## Prüfung

    python3 -m unittest discover -s projects/gandalf/tests -q
    python3 -m projects.gandalf.preflight
    python3 -m projects.gandalf.run_b3 --diagnostic --games 12 --seed 941000 --out /tmp/gandalf_diag_new.jsonl
    python3 -m projects.gandalf.archive_review --seed 960000 --games 300 --out /tmp/gandalf_original_repeat

## Ergebnis

Der gepaarte Vergleich spricht gegen die pauschale Aggro-Umstellung. Das wiederhergestellte Original erreichte mit dem aktuellen Piloten 51 Siege, 247 Niederlagen und 2 Zuglimits, entsprechend 17,11 % WR der entschiedenen Partien. Einzelne Tausche wurden nicht belastbar bestätigt.

Unter `results/original_restored_b3_n300/` liegen alle Kartenwerte, drei vollständige Diagnoseprotokolle und das Laufmanifest. Unter `results/optimization_review/` liegen die gepaarten Vergleiche und die Begründung. V1- und frühere strategische Läufe bleiben historische Ergebnisse ihrer jeweiligen Listen.

## Grenzen

Die Gegner sind abstrakte B3-Profile. Der Pilot verwendet Heuristiken für Timing, Modi und Prioritätsfenster. Deterministische Spielpfade decken nicht sämtliche Magic-Regelinteraktionen ab. Karten-WR sind bedingte Beobachtungen und keine kausalen Effekte. Der experimentelle Combat-Pilot wurde nicht übernommen.
