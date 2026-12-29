# Zurgo · erster N300-Lauf

Je 300 Versuche gegen die bestehenden B3- und B4-Profile, mit gepaarten Seeds 12000–12299 und rotierendem Sitz. Keine Änderung am Pilot zwischen den gewerteten Partien.

| Profil | Siege | Niederlagen | Rundenlimit | Zeitlimit | WR abgeschlossene Spiele |
| --- | ---: | ---: | ---: | ---: | ---: |
| B3 | 136 | 157 | 6 | 1 | 46,4 % |
| B4 | 47 | 250 | 2 | 1 | 15,8 % |

Die mittlere Sieg-Runde beträgt 9,83 bei B3 und 9,79 bei B4. Technische Fälle sind aus den Quoten ausgeschlossen. Die Stichprobe beschreibt den vorhandenen Pilot und die abstrakten Gegnerprofile. Sie ist keine Schätzung für reale Commander-Tische.

## Karten

[Sortierbare Gesamtliste](n300/cards.html) und [CSV](n300/cards.csv) enthalten alle 96 verschiedenen Karten. Zugriff umfasst Starthand und protokollierte Zugriffe. Gespielt umfasst Ausspielen und Landspiel. R4 bezieht sich auf die Spielrunde. Die Kommandozone zählt nicht als Zugriff. Die Werte sind auf Spiele bezogen, in denen die Karte mindestens einmal die jeweilige Bedingung erfüllt. Die Auswertung enthält keine gewichteten Siegquoten oder kausalen Kartenbewertungen.

[Rohdaten](n300/results.json) enthalten Seeds, Ergebnisse, technische Fälle und Zähler. Der Acht-Sekunden-Wächter begrenzt einzelne Spiele. Ein langsamer Kampf bei Seed 12045 führte zur Zwischenspeicherung der Besitzer im Zurgo-Adapter. Gemeinsame Engine und Gegnerprofile blieben unverändert.

## Reproduktion

```sh
PYTHONDONTWRITEBYTECODE=1 python3 projects/zurgo/run_n300.py /tmp/zurgo-n300.json
PYTHONDONTWRITEBYTECODE=1 python3 -m projects.zurgo.n300_report
```

Der Berichtsgenerator liest die eingecheckten Rohdaten. Für eine neue Auswertung die neue Datei nach `projects/zurgo/n300/results.json` kopieren. Zeitlimits können je nach Rechner abweichen. Vor weiteren Stärkeentscheidungen sind die technischen Fälle und die Pilotentscheidungen bei Schutz und Opfern zu prüfen.

Die Spalte Gespielt erfasst Land-Ereignisse. Fetchländer werden dabei als Zugriff erfasst, ihr gesuchtes Land als gespielt. Die Fetchländer können deshalb zu niedrige Spielzahlen zeigen.
