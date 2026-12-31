# Charismatic Conqueror – Implementierungsprüfung

## Befund

Die Eintrittsprüfung konnte vor der endgültigen Typzuweisung des
gegnerischen Permanents erfolgen. Zudem konnte ein generisches Land
im portablen Gegneradapter irrtümlich den Artefakttyp erhalten.
Die Prüfung erfolgt nun nach der Typzuweisung. Generische gegnerische
Länder werden als Länder abgebildet. Explizite Artefaktländer müssen
bei einer späteren Erweiterung eine eigene Typzuweisung erhalten.

Ein bereits phasenverschobenes Permanent kann bei der Auflösung nicht
getappt werden. Der Gegner erzeugt dann keinen Tap, der Zurgo-Pilot
erhält den Vampir. Die Fähigkeit bleibt nach Entfernen der Quelle
auf dem Stapel.

## Nachweise

`python3 -m unittest projects.zurgo.charismatic_conqueror_tests -v`

Die Tests prüfen Wachsamkeit, gegnerische Kreaturen und Artefakte,
Haste, bereits getappte sowie nicht qualifizierende Permanents,
Entfernen und Phasenverschiebung vor Auflösung, Entfernen der Quelle,
Delney und die endgültigen Gegnertypen. Eigene Permanents lösen die
Fähigkeit nicht aus. Die erzeugten Vampire besitzen Lebensverknüpfung.

Die gezielte Regression mit Integration, Sideboard, GC, Face-Breaker,
Gegnerpfad und Pilotentscheidungen umfasst 179 bestandene Tests.

## Grenzen

Die Wahl des Gegners ist heuristisch. Nicht durch Eile begünstigte
Kreaturen werden in der Regel getappt. Bei Artefakten und Kreaturen
mit Eile gibt das Modell meist den Vampir. Eine vollständige
strategische Bewertung von Manaquellen, Wachsamkeit und künftigen
Kampfphasen fehlt. Es wurde kein statistischer Lauf durchgeführt.
