# Zielobjekte der Gegner im Zurgo-Adapter

## Umfang

Bestehende gegnerische Pieces werden mit einem Zonenobjekt verknüpft.
Farbe, Typ, Zielbarkeit und Zone werden beim Zielen geprüft. Ein Phasing
ändert die Zone nicht. Tokens verschwinden nach dem Verlassen des Battlefields.

Für Profile mit Blau erhalten 55 % der unbenannten Engine-Slots eine
Rhystic-Study- oder Mystic-Remora-Identität und 25 % der Part-Slots
Intruder Alarm. Blaue Nichtcommander-Kreaturen erhalten bei geeigneten
Slots Namen wie Consecrated Sphinx, Displacer Kitten oder Hullbreaker Horror.
Bei bisher farblich unbekannten Slots dieser Profile gilt zusätzlich eine
4%-Chance für ein generisches blaues Objekt. Die Zufallswahl ist pro Piece
reproduzierbar und verändert die Zufallsfolge des Spiels nicht.

Die Namen sind Rollenproxies. Mana, Stärke, Einkommen und Comboabläufe
folgen weiterhin dem bestehenden Lab-Modell. Insbesondere werden
Rhystic-Zahlungen, Remora-Upkeep und Kitten- oder Alarm-Combosequenzen
nicht einzeln simuliert. Die angegebenen Anteile sind Modellannahmen,
keine gemessenen Metagame-Häufigkeiten.

## Spells

Benannte gegnerische Antworten erhalten während ihrer Auflösung ein
Stack-Objekt mit Farbe und Typ. Die bestehenden blauen Removal-, Counter-
und Wipe-Namen können bei relevanten Fenstern vom Zurgo-Piloten
geblastet werden. Supreme Verdict bleibt uncounterbar. Die vorhandene
Priorisierung der Gegner und ihre Antwortpools bleiben erhalten.
Nicht benannte abstrakte Aktionen sind weiterhin keine konkreten Spells.

## Nachweis

```sh
python3 -m unittest projects.zurgo.opponent_representation_tests \
  projects.zurgo.opponent_path_tests projects.zurgo.decision_regression_tests \
  projects.zurgo.sideboard_path_tests -q
```

Die Tests prüfen B3/B4-Permanents, nichtblaue und nicht zielbare Objekte,
blaue Counter und Removal, uncounterbare und nichtblaue Wipes sowie Zonen.
Kartenreferenzen
[Commander Brackets Update](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-april-22-2025)
und [Thassa’s Oracle Release Notes](https://magic.wizards.com/en/news/feature/theros-beyond-death-release-notes-2020-01-10).
