# Zurgo-Pilotprüfung

Der Schwerpunkt liegt auf dem eigenen Deck. Die gemeinsame Engine und die Gegnerprofile bleiben unverändert.

## Änderungen

- Mana wird nur für nutzbare Schutzoptionen reserviert. Ein alleiniger Deflecting Swat hält kein Mana zurück.
- Kostenlose Flawless Maneuver benötigt keine Manreserve.
- Clever Concealment berücksichtigt Convoke bei der Reserveprüfung.
- Angriffsauslöser und Firebending erhalten hohe Priorität. Bei anderen wertvollen Kreaturen wird die Angriffsbereitschaft reduziert. Die gemeinsame Kampfplanung bleibt bestehen.

## Nachweis

`python3 -m unittest projects.zurgo.pilot_review_tests -q` prüft vier Entscheidungen. Die kurze Diagnose wurde erneut für B3 und B4 ausgeführt. B3 endete 4/6 und B4 2/8. Die Evidenz steht in [full_diagnostic_evidence.json](full_diagnostic_evidence.json).

Die Pilotprüfung deckt diese Entscheidungen gezielt ab. Die Angriffsbewertung bleibt heuristisch. Opferzeitpunkte, Schutzentscheidungen bei mehreren Optionen und die Auswahl zusätzlicher Kämpfe sind weiterhin nur teilweise systematisch verglichen. Die Diagnose erlaubt keine belastbare Stärkeaussage. N300 wurde nicht ausgeführt.
