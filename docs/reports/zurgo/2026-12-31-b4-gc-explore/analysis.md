# Zurgo B4 – Game-Changer-Exploration

## Design und Ergebnis

Referenz ist unverändert `b4-36-land-revert` mit 36 Landplätzen.
Ancient Tomb entfällt als Land. Die acht Nichtland-Kandidaten sind
Bolas's Citadel, Underworld Breach, Smothering Tithe, Vampiric Tutor,
The One Ring, Orcish Bowmasters, Demonic Tutor und Jeska's Will.

Sechs unabhängige Seed-Blöcke enthalten je acht zufällige Varianten
mit vier Ein- und vier Ausbauten sowie eine gemeinsame Referenz.
Jeder Kandidat ist pro Block in vier Varianten enthalten. Es werden
nur Nichtländer entfernt. Teferi's Protection bleibt als bestehender
Game Changer erhalten. Insgesamt 2'160 Versuche, davon 2'147 gültige
Partien mit 529 Siegen. Elf Rundenlimits und zwei Zeitlimits wurden
aus den Winrates ausgeschlossen. Mehrere Rundenlimits betreffen
denselben Seed. Es gab keine automatischen Wiederholungen.

Die Kandidatenliste in `candidates.csv` zeigt Delta als Deck-WR mit
minus ohne Karte über die 48 Varianten. Das ist eine beobachtete
Assoziation mit wechselnden Begleitkarten. Die Intervallgrenzen
verwenden die sechs Blockdifferenzen als unabhängige Einheiten
(t-Verteilung, fünf Freiheitsgrade). Sie sind explorativ und nicht
für Mehrfachvergleiche korrigiert. Die 40 Partien je Variante teilen
Seeds innerhalb eines Blocks. Einzelne Wechsel sind damit nicht
kausal identifiziert. Die gepaarten Variantenwerte stehen in
`variants.csv`. Alle Kartenmetriken umfassen gültige Spiele aus
Varianten und Referenzen, jede Referenz nur einmal.

## Interpretation

Bolas's Citadel ist der erste Kandidat für einen gezielten Bestätigungstest.
Die hohe Played-WR beruht auf 70 Spielen und kann durch die Auswahl
spielbarer Situationen begünstigt sein. Underworld Breach zeigt
positives Delta bei schwächeren bedingten Werten. Nur vier
Escape-Casts wurden im gesamten Lauf registriert. Vor einer Aufnahme
ist ein Einzeltest mit Friedhofs- und Kombinationsdiagnostik sinnvoll.
Smothering Tithe bleibt ein Kandidat. Das Modell lässt Gegner bei
mindestens vier verfügbarem Mana zwei Mana zahlen. 962 Zahlungen
und 23 erzeugte Schätze zeigen die starke Abhängigkeit von dieser
vereinfachten Gegnerentscheidung. Das Modell muss vor einer
abschliessenden Tithe-Bewertung geprüft werden.

Vampiric Tutor und The One Ring liegen beim Delta nahe null.
Orcish Bowmasters hat eine hohe Drawn-WR, sein Delta ist leicht
negativ. Demonic Tutor und Jeska's Will erhalten vorerst geringere
Priorität. Keine Karte wurde in die Referenzliste übernommen.

## Tutorentscheidungen

Der Pilot bewertet legale Ziele anhand der aktuellen Hand, des
Spielfelds, der verfügbaren Manaquellen und der Kosten. Bei
Mana- oder Landmangel kommen Sol Ring, Signets und bei einem
direkten Tutor ein fehlendes Land in Betracht. Bei fehlendem
Kartennachschub werden Skullclamp (besonders mit Tokens),
Esper Sentinel, The One Ring oder Bolas's Citadel bevorzugt.
Bei breitem Board gewinnen Schutz und Abschlusskarten an Wert,
beispielsweise Teferi's Protection, Purphoros, Warleader's Call,
Marionette Apprentice, Isshin oder Aurelia. Opfermöglichkeiten
erhalten bei Zurgo und vorhandenen Tokens zusätzliche Punkte.
Topdeck-Tutoren berücksichtigen die Verzögerung. Nicht enthaltene
Karten sind keine Ziele. Die Bewertung ist eine Heuristik ohne
vollständigen Lookahead. `behavior.json` zählt Tutor-Bewertungen
einschliesslich Vorschauen, keine aufgelösten Suchen. Tatsächliche
Tutorzugriffe sind separat in `cards.csv` erfasst.

## Modellgrenzen

Breach bietet im eigenen Hauptspiel legale Friedhofszauber mit
Mana- und Exilkosten an und opfert die Verzauberung am Endsegment.
Die Pilotwahl priorisiert reguläre Entwicklung vor Escape.
Die allgemeine Gegner- und Prioritätsabstraktion bleibt bestehen.
Tithe-Normalzüge werden über den Zugstart, weitere modellierte
Ziehvorgänge über Ressourcenereignisse erfasst. Die Entscheidung
über Zahlung verwendet eine feste Manareserve. Aussagen gelten
für dieses Modell und diese B4-Kohorte.
