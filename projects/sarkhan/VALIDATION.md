# Sarkhan B3 – Validierung

Die eingereichte Liste in baseline.txt bleibt unverändert. Core und allgemeine
Gegnerlogik bleiben unverändert.

## Invasion of Tarkir

Die Pilotentscheidung vergleicht das Angriffsziel Spieler mit der Niederlage
der Siege. Ein unmittelbar tödlicher Spielerangriff hat Vorrang. Der Pilot
wählt bei erreichbarer Verteidigungsschwelle möglichst wenig umgeleiteten
Schaden und prüft legale Blocker nach Reaktionen erneut. Angriffsschaden wird
in den jeweiligen Erstschlag-/Normalschadensschritten verrechnet. Die
Rückseite wird als Zauberspruch gewirkt und kann neutralisiert werden.

Das bestehende Lab bildet Angriffsziele als Spielerindizes ab. Die lokale
Erweiterung leitet nur Angriffe ohne verfügbare legale Blocker um. Sie
modelliert keine Blockerzuteilung für Battles und kann daher lohnende
Angriffe auslassen. Angriffssteuern des beschützenden Spielers werden im
Core bereits vor der Umleitung bezahlt. Diese Vereinfachung bleibt offen.

## Nachweise

Ausführung aus dem Repository-Stamm

    python -m unittest discover -s projects/sarkhan/tests -q
    python -m projects.sarkhan.preflight

Die Diagnoseläufe verwenden `run_b3 --diagnostic --games 12`. Sie dienen
der Pfadprüfung, nicht der Kartenbewertung. Bei Seed 970000–970011 ergaben
sich 3 Siege, 7 Niederlagen und 2 Rundenlimits. Ein protokollierter
Invasion-Angriff führte zum Wirken von Defiant Thundermaw. Limits sind
unvollständige Spiele.

Die per Karte dokumentierten Testreferenzen belegen einzelne Pfade.
Sie sind kein Nachweis vollständiger Regelabdeckung. Siehe
pilot_validation.json und STEEL_INTERFACE.md. Die gemeinsame Erzeugung gegnerischer Manawerte wurde aus main integriert und mit den Lab- und Sarkhan-Tests geprüft. Der N300-Lauf ist unter results/b3-n300-mana-v1 dokumentiert.
