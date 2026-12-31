# Gandalf B3 – Diagnose und Vorbereitung der Exploration

## Stand

Die aktive Originalliste bleibt unverändert. Als fremde Referenz gilt die zweite vom Nutzer gepostete Liste mit Gandalf, Party Guest und Niv-Mizzet, the Firemind. Die 100 verschiedenen Kartennamen stehen in foreign_reference.txt. Treasure- und Sculpture-Treasure-Tokens sind keine Deckkarten. Doppelseitige Karten sind unter ihrem Vorderseitennamen erfasst.

Der Pool enthält 100 Originalkarten inklusive Commander, 44 ursprüngliche Sideboard-Karten und 50 weitere verschiedene Namen aus der fremden Liste. Chrome Mox, Lion's Eye Diamond und Mox Amber sind als permanentes schnelles Mana für B3 ausgeschlossen. Damit bleiben 91 grundsätzlich geeignete Kandidaten ausserhalb des Originaldecks. Die drei GC-Slots, eine einzelne Extra-Turn-Karte und die dokumentierten Zweikartenkombinationen werden bei der Variantenauswahl kontrolliert. Die Bracket-Einstufung hängt auch von der Spielabsicht ab.

Oracle-Daten für die 24 bislang fehlenden Namen stammen vom Scryfall-Named-Endpunkt. Die bestehende Oracle-Datei wurde nicht überschrieben. Die GC-Einstufung verwendet das [offizielle Update vom 14. Dezember 2026](https://magic.wizards.com/en/news/announcements/commander-brackets-beta-update-december-14-2026).

## Diagnose

Zwölf instrumentierte Replays mit den Seeds 960000–960024 wurden aus dem früheren N300-Kohort geschichtet ausgewählt, acht Niederlagen und vier Siege. Ergebnis und Rundenzahl stimmen jeweils mit dem Kohort überein. Die vollständigen Ereignis- und Entscheidungslogs stehen in results/pool_diagnostics/games.jsonl. Die Auswahl eignet sich zur Fehlersuche und liefert keine neue Schätzung der Siegquote.

Von 90 protokollierten Gandalf-Auflösungen hatten 30 keine Karte in der zulässigen Kandidatenliste. Bei 33 weiteren gab es Kandidaten, aber keine Auswahl. 27 wählten eine Karte. Diese Auswahlzahlen sind keine garantierten erfolgreichen Casts. Die 33 Fälle müssen nach fehlenden Zielen, Kosten und Bewertung weiter unterschieden werden.

- Seed 960003 verlor in Runde 14. In Zug 8 und 9 waren nur Gegenzauber ohne Stack-Ziel verfügbar. Weitere Legenden allein lösen dieses Problem nicht.
- Seed 960012 gewann in Runde 14. In Zug 5 wurde Urza's Ruinous Blast bei drei legendären Wizards gewählt. In den folgenden Zügen blieb unter anderem An Offer You Can't Refuse ohne Ziel.

## Vorbereitung und Blocker

pool_inventory.csv erfasst alle Quellen und Ausschlüsse. Ein einfacher Pfadversuch in pool_path_probe.csv ergab 74 erfolgreiche Grundpfade und 17 fehlgeschlagene. Ein permanenter Cast kann auch ohne implementierte Fähigkeit erfolgreich sein. Daher ist kein Kandidat allein aufgrund dieses Versuchs verhaltensgeprüft. Die 91 Kandidaten sind noch nicht im Validierungsregister freigegeben.

Marsh Flats erhielt die korrekten Plains/Swamp-Fetchtypen und einen deterministischen Fetch-Test. Die übrigen Lücken erfordern relevante Regeln und Pilotentscheidungen sowie positive und negative Tests. Core und Gegnerlogik wurden nicht geändert.

run_pool.py bereitet die adaptive Exploration mit zehn gleichzeitigen Tauschen, maximal 300 Spielen je Variante und einem Gesamtbudget von höchstens 5000 vor. Es stoppt vor Simulationen bei fehlender Verhaltensfreigabe. Der aktuelle Preflight meldet 91 nicht registrierte Kandidaten. **Es wurde kein vollständiger Exploratory-Swap-Lauf gestartet.** Die Ausgabe ist noch kein Kartenranking.

## Befehle

    python3 -m projects.gandalf.diagnose_pool
    python3 -m projects.gandalf.pool_review
    python3 -m projects.gandalf.probe_pool
    python3 -m projects.gandalf.run_pool
    python3 -m unittest discover -s projects/gandalf/tests -q

Erst nach Implementierung und relevanten deterministischen Tests aller Kandidaten sowie Registrierung in pool_validation.json darf run_pool mit --execute --out <neuer-Ordner> gestartet werden. Ergebnisse bei ausgeschöpftem Budget bleiben als budget_limited gekennzeichnet. Keine automatische Deckänderung.

## Zukünftige Kandidaten

future_testpool.txt und future_pool_inventory.csv halten die 18 zusätzlich genannten Karten fest. Elf sind neu, drei stehen im Originalhauptdeck, drei im ursprünglichen Sideboard und Emry in der fremden Referenz. Alle 18 sind farblich für Jeskai geeignet und laut gespeicherten Oracle-Daten Commander-legal. Sie sind für spätere Tests vorgemerkt und wurden dem laufenden Explorationspool nicht automatisch hinzugefügt. Die Namen von Sakashima und Rasputin wurden an die Oracle-Schreibweise angepasst.
