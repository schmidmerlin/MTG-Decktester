# Gandalf B3 – Listen- und Pilotreview

## Entscheidung

Die ursprüngliche Liste ist wieder aktiv. Legendary Aggro V1 bleibt in deck_v1_legendary_aggro.txt erhalten. Keine der getesteten Einzeländerungen wird übernommen. Der bestehende strategische Pilot bleibt aktiv. Core und Gegnerlogik wurden nicht verändert.

## Befunde

| Vergleich | Seeds | Siege / Niederlagen / Limits |
|---|---|---|
| V1, erster Vergleich | 950000–950079 | 9 / 70 / 1 |
| V1-Korrekturkandidat | identisch | 16 / 63 / 1 |
| Original | identisch | 20 / 59 / 1 |
| Original, Hybridvergleich | 950080–950159 | 20 / 58 / 2 |
| Hybrid mit vier Tauschen | identisch | 14 / 66 / 0 |
| Hybrid mit acht Tauschen | identisch | 16 / 64 / 0 |
| Original, Bestätigung | 960000–960299 | 51 / 247 / 2 |
| Alania → Kykar | identisch | 53 / 246 / 1 |
| Zusätzlich Capstone → Path of the Pyromancer | identisch | 49 / 250 / 1 |
| Original, Standardpilot | 961000–961099 | 19 / 81 / 0 |
| Experimenteller Combat-Pilot | identisch | 14 / 86 / 0 |

WR verwendet entschiedene Partien. Beim Einzeltausch Alania → Kykar beträgt die gepaarte Differenz auf 298 beidseitig entschiedenen Partien +0,67 Prozentpunkte, approximatives 95%-Intervall −1,79 bis +3,14. Kein belastbarer Gewinn. Beim kombinierten Tausch beträgt die Differenz −0,67 Punkte, Intervall −4,03 bis +2,69. Seeds koppeln die Partien, Zufallsverläufe können sich durch Aktionen dennoch unterscheiden. Die Exploration ist keine unabhängige Bestätigung.

## Erklärung und Grenzen

V1 änderte 38 Hauptdeckslots auf einmal. Die höhere Konzentration auf Legenden ging mit dem Verlust von Trigger-Verstärkern und flexibler Interaktion einher. Zusätzliche Kampfphasen benötigen oft erst ein hinreichendes Board und teils weitere Kosten. Diese strukturellen Gründe sind Hypothesen für den Rückgang, keine einzeln nachgewiesenen Kartenwirkungen. Im ersten Vergleich hatte V1 durchschnittlich 5,55 Gandalf-Auflösungen gegenüber 5,99 beim Original. Mehr legendäre Wizards allein garantieren keine sinnvolle freie Zauberauswahl.

Der Combat-Pilot, der Tap-Fähigkeiten stärker gegen Angriffe abwägt, zeigte im kleinen Vergleich keinen Vorteil und bleibt experimentell. Gegner und Prioritätsfenster sind abstrahiert. Bedingte Karten-WR sind keine kausalen Beiträge. Zwei Partien des bestätigten Original-Laufs erreichten das Zuglimit. Die vollständigen Kartenwerte und drei Diagnoseprotokolle liegen unter original_restored_b3_n300.

## Reproduktion

Von der Repository-Wurzel aus:

    python3 -m projects.gandalf.compare_aggro --variants v1 candidate original --seed 950000 --games 80 --out /tmp/gandalf_compare_repeat
    python3 -m projects.gandalf.compare_aggro --variants original swap1 kykar_path --seed 960000 --games 300 --out /tmp/gandalf_confirm_repeat
    python3 -m projects.gandalf.archive_review --seed 960000 --games 300 --out /tmp/gandalf_original_repeat

Die CSV-Dateien enthalten Ergebnisse pro Seed und Sitz. JSON-Dateien enthalten die jeweiligen Zusammenfassungen und Tausche.
