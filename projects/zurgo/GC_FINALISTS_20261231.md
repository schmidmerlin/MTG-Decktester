# GC-Auswahl und nächster Testpool

Basis ist die unveränderte 36-Land-Liste aus
`experiments/b4-36-land-revert/list.json`. Teferi's Protection zählt zu
den drei gewünschten GC-Slots. Die Liste wird durch das Screening nicht
automatisch geändert.

## Verfahren

B4, 300 gültige gepaarte Partien je Kandidat. Ein zufälliger
Nichtland-Cut pro Partie, Top 20 nach früherer Drawn-WR und Teferi's
Protection geschützt. Für alle Kandidaten dieselbe Seed-, Sitz- und
Cut-Folge. Die unveränderte Referenz wird einmal gespielt und für die
schwarzen Tutoren wiederverwendet. Der Lauf speichert maximal 320
Versuche pro Arm. Die Auswertung verwendet die ersten 300 gültigen
Paare. Die übrigen Versuche sind im Rohdatensatz enthalten.

Erfasst werden Drawn, Played und T4 mit N und Wilson-Intervallen
sowie gepaarte Deck-WR-Differenzen. Die Kartenauswertung hat Vorrang
bei der Beurteilung des praktischen Einsatzes. Kleine Stichproben und
überlappende Intervalle begrenzen die Auswahl. Die ersten vier Arme
verwendeten TutorPilot; der zweite Teil ergänzt ausschliesslich den
Imperial-Seal-Pfad in BlackTutorPilot. Für die anderen Karten erbt
dieser Pilot unverändert TutorPilot.

## Weiterer Testpool

Die folgenden Karten bleiben Kandidaten für spätere Nicht-GC-Tests.
Es wurden dafür noch keine statistischen Partien gestartet.

- Iroas, God of Victory
- Ophiomancer
- Bartolomé del Presidio
- Yawgmoth, Thran Physician
- Simian Spirit Guide
- Pyroblast
- Red Elemental Blast
- Archivist of Oghma
- Ranger-Captain of Eos
- Akroma's Will
- Boros Charm
- Dawn's Truce
- Stridehangar Automaton
- Aggravated Assault

Aggravated Assault und Stridehangar wurden gezielt auf dem
Spielpfad geprüft. Die Token-Erweiterung von Stridehangar gilt nur
für Ereignisse, die Artefakt-Tokens erzeugen. Die zusätzlich erzeugten
Thopter übernehmen eine an dieses Ereignis gebundene verzögerte
Opferung. Ein späteres separates Opfern eines ursprünglichen Tokens
opfert den Thopter nicht automatisch. Permanente Tokens bleiben
erhalten. Die statische +1/+1-Fähigkeit gilt für eigene Thopter.

Akroma's Will benötigt vor einem statistischen Einsatz noch eine
vollständige Prüfung beider Modi einschliesslich Schutz und
Commander-Bedingung. Boros Charm benötigt eine erneute
pfadspezifische Prüfung aller Modi. Die übrigen Karten haben
bestehende Einzeltests im Zurgo-Register. Vor einem neuen Poollauf
ist der vollständige Preflight für die konkrete Auswahl auszuführen.

Regeltext zu Stridehangar und Token-Ersatz
[Wizards Aetherdrift Release Notes](https://magic.wizards.com/en/news/feature/aetherdrift-release-notes).
GC-Liste
[Wizards Commander](https://magic.wizards.com/en/formats/commander).
