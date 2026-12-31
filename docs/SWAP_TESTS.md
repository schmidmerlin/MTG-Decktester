> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

# Swap-Tests

## Zweck und Umfang

Explorative Swaps erfassen breite Daten über Karten und Deckzusammensetzungen. Einschränkende Swaps prüfen anschliessend, welche Änderungen in einem eingeschränkten Suchraum besonders vielversprechend sind. Erst gezielte Einzelvergleiche erlauben Aussagen über einen konkreten Austausch. Alle Ergebnisse gelten für die dokumentierten Testbedingungen.

## Exploratory Swaps

- Ausgangsliste und Testboard vor dem Start registrieren. Commander bleibt separat. Aus dem Maindeck und dem verfügbaren Testboard gleich viele Karten zufällig ohne Zurücklegen ziehen und austauschen. Im normalen freien Verfahren dürfen Länder gegen Nichtländer und umgekehrt getauscht werden. Für ausdrücklich landgeschützte Hochtests gilt die Ausnahme unten. Keine Kategorien, Ranglisten, geschützten Slots oder festen Paare vorgeben. Decklegalität, Farbidentität, Singleton und Deckgrösse bleiben zwingend.
- Startgrenzen für die maximale Anzahl gleichzeitig getauschter Karten pro Seite sind vorläufige praktische Werte. Sie sind keine statistisch bewiesenen Optima.

| Testboard-Grösse | Maximaler Startwert |
|---:|---:|
| 1–5 | 1–2 |
| 6–15 | 3 |
| 16–30 | 5 |
| 31–50 | 6 |
| 51–75 | 8 |
| 76–100+ | 10 |

Nie mehr Karten tauschen als auf beiden Seiten verfügbar sind. Die tatsächlich verwendete Swapzahl vor dem Lauf festlegen und speichern. Bei Bedarf getrennt gekennzeichnete Versuchsreihen mit anderer Swapzahl durchführen. Länder bleiben in der freien Auswahl.
- Jede Variante erhält eine eigene Liste und einen Hash. Gegner, Sitze, Seeds, Pilot und Engineversion dokumentieren. Zufallsauswahl und Spielzufall getrennt initialisieren. Zunächst 30–50 Partien pro Variante spielen und bei Bedarf in Blöcken ergänzen. Maximal 300 Partien pro Variante. Mehrere Varianten desselben explorativen Durchlaufs liefern gemeinsam Kartenbeobachtungen innerhalb seiner Testbedingungen. Andere Durchläufe bleiben getrennt.
- Alle Partien und ihre Deckzusammensetzung erfassen, auch Niederlagen, Remis, Limits und Fehler. Pro Karte mindestens 100 natürliche Zugriffe und 40 Zugriffe bis einschliesslich eigenem Zug 4 anstreben. Beobachtungen aus allen geeigneten Partien verwenden. Bei unzureichendem N weitere zufällige Varianten im gleichen Versuchsdesign prüfen. Grenzen offen ausweisen. Keine künstliche Gleichsetzung von gezogener und gespielter Karte.

## Wiederholung und Abdeckung

Für S Testboard-Karten und k zufällige Swaps beträgt die Aufnahmechance einer Karte k/S je Variante. Bei G Partien ist die erwartete frühe Abdeckung ungefähr G × k/S × p(T4). Bei 99 Bibliothekskarten und elf frühen natürlichen Karten ist p(T4) näherungsweise 11/99. Mulligans, zusätzliche Karten und frühe Spielenden verändern den Wert. Für eine Maindeckkarte gilt entsprechend die Wahrscheinlichkeit, im Deck zu bleiben. Die tatsächlichen Zugriffszähler sind massgeblich.

Bei 30 Testboard-Karten und fünf Swaps ergeben sich für 40 frühe Zugriffe je Kandidat etwa 2'160 Partien über alle Varianten. Bei 100 Karten und zehn Swaps sind es etwa 3'600. Das sind Erwartungswerte pro Karte. Für die gleichzeitige Abdeckung aller Karten kann mehr nötig sein.

Nach jedem Block die tatsächlichen natürlichen und frühen Zugriffe aller Karten prüfen. Weitere Varianten bevorzugt aus unterrepräsentierten Karten zufällig ziehen, wenn reine Zufallsziehung die Abdeckung zu ungleich macht. Auswahlverfahren und Aufnahmechancen protokollieren. Keine Auswahl nach bisheriger Winrate in der Exploration. Die unbeschränkte Zufallsziehung bleibt als Alternative verfügbar. Alle Karten mit zu geringem N kennzeichnen. Die Mindestwerte 100/40 dienen der Exploration und garantieren keine präzise Rangfolge.

Bei einer WR um 50 % beträgt die ungefähre 95%-Fehlerspanne bei unabhängigen Spielen für N=40 rund ±15,5 Prozentpunkte, für N=100 ±9,8 und für N=300 ±5,7. Gemeinsame Varianten und gepaarte Seeds können Abhängigkeiten erzeugen. Kleine Unterschiede daher vorsichtig interpretieren.

- Für jede tatsächlich vorgekommene Landanzahl, Rampanzahl und Kreaturenanzahl separat die Total-WR ausweisen. Je Anzahl gültige Partien, Siege und Unsicherheit zeigen. Zahlen aus der jeweiligen Startdeckliste ermitteln. Kategorien und Zählweise vorab festlegen. Ramp kann zugleich Kreatur sein. Kategorien daher unabhängig zählen. Ramp umfasst die vorab registrierten Mana-Beschleuniger, reguläre Länder zählen separat. Bei MDFCs die festgelegte Deckklassifikation konsistent verwenden und dokumentieren.
- Zusätzlich alle drei Karten-WRs aus REPORTING.md aus sämtlichen passenden Spielen berechnen. Beobachtungszahlen, Siege, Unsicherheit, Rangsumme, Gesamt-WR und Tutorzugriff getrennt ausweisen. Keine Baseline-only-Auswertung. Häufig gemeinsam auftretende Karten und Deckgrössenänderungen der Kategorien können die Werte verzerren. Die Auswertung liefert Hypothesen, keine isolierten Karteneffekte.

## Card Classification

Die qualitative Bewertung betrachtet den gesamten getesteten Mainboard- und
Testboard-Pool aus Sicht des Testdecks. Entscheidend ist, ob eine Karte unter
den verfügbaren Alternativen einen knappen Deckslot verdient. Eine spielbare
Karte ist nicht automatisch konkurrenzfähig. Es gibt genau drei Tags.

- `Strong` bedeutet, dass Rolle, Decksynergie und Messwerte gemeinsam einen
  konkurrenzfähigen Beitrag stützen. Im aktiven Pool behalten.
- `Uncertain` setzt eine konkrete offene Entscheidung voraus. Die Karte hat
  eine realistische Chance auf einen Slot und zusätzliche Evidenz könnte das
  Urteil ändern. Den offenen Punkt und gegebenenfalls den kleinsten sinnvollen
  Folgetest nennen. Keine pauschale Verlängerung aller Uncertain-Karten.
- `Weak` bedeutet, dass die Karte im Vergleich zu verfügbaren Alternativen
  voraussichtlich keinen Slot verdient. Aus dem aktiven Testpool ausschliessen,
  mit `# OUT`, Begründung und Ergebnisreferenz im Register dokumentieren.
  Ein Ausschluss ändert keine Deckliste automatisch.

Zuerst Rolle, Kosten, Einsatzbedingungen und Alternativen unabhängig von den
Messwerten beurteilen. Danach Drawn-, Played- und T4-WR mit jeweiligem N,
Intervallen und Rangsumme gemeinsam prüfen. Die Verteilung des gesamten
vergleichbaren Pools und die Konkurrenz für dieselbe Funktion als dynamische
Referenz nutzen. Keine festen Tag-Quoten oder universellen WR-Grenzen erzwingen.
Die drei bedingten, überlappenden Kennzahlen sind keine unabhängigen Belege
für einen kausalen Karteneffekt. Bei Mehrfachswaps Wechselwirkungen und
tatsächliche Entnahmeexposition beachten. Regression ist optionale Diagnostik.

Die Entscheidung darf bei begrenztem N getroffen werden, wenn Rolle,
Alternativen und Ergebnisse auch bei plausibel günstigeren Werten keinen
überzeugenden Slot erwarten lassen. Unsicherheit bei kleinen oder fehlenden
Stichproben, unvollständiger Pilotlogik oder entscheidenden Wechselwirkungen
offenlegen. Hohe Played-WR kann günstige Einsatzselektion widerspiegeln.
Ein tiefer T4-Wert ist für einen späten Finisher anders zu bewerten als für Ramp.
`High Situationality` bleibt ein separates fachliches Flag und schützt nicht
automatisch vor Weak. Es ist kein vierter Tag.

Nutzer können alle Tags und Flags überschreiben. `Protected` verhindert
Entnahme bis zur Aufhebung. Ein `Strong`-Override kennzeichnet strategische
Priorität. Originalurteil, Override und Begründung getrennt erhalten. Overrides
verändern keine Messwerte. Frühere Läufe getrennt halten. Bei einer erneuten
Gesamtbewertung zuerst den letzten vollständigen Pool prüfen, danach bei Bedarf
neuere eingeschränkte Läufe separat heranziehen und Änderungen begründen.

## Stress Tests

Ein Stress Test Request ist in jeder Phase möglich. Die Belastung und eine unveränderte Referenz vorab definieren. Die drei Kartenfunktionen Interaction, Protection und Removal getrennt prüfen, wenn die Belastung sie unterschiedlich betrifft. Ein Stress Impact Report zeigt nur auffällige Karten beim natürlichen Ziehen, positiv oder negativ. Die vollständigen Messwerte bleiben gespeichert. Weitere Definitionen und offene Entscheidungen stehen in [STRESS_TESTS.md](STRESS_TESTS.md).

Bracket Contrast ist ein eigener Zusatztest für dieselbe Grundliste in zwei Brackets. Sein Abs. Effect ist |B3 std. − B4 std.| je Drawn, Played und T4. Er ersetzt keinen gezielten Stresstest. Siehe [BRACKET_CONTRAST.md](BRACKET_CONTRAST.md).

## Repeated Exploratory Swaps

Nach Klassifikation und gegebenenfalls Stresstests kann der Nutzer den Suchraum festlegen. Beispielweise dürfen im Maindeck nur Weak und Uncertain heraus und aus dem Sideboard nur Uncertain und Strong hinein. Die tatsächliche Auswahl folgt den wirksamen Tags inklusive Nutzer-Overrides. Andere Grenzen sind auf Nutzeranweisung möglich.

Das explorative Verfahren mit zufälligen Mehrfachswaps und Abdeckungszählern kann innerhalb dieses Pools erneut laufen. Nur Beobachtungen des aktuellen Durchlaufs für dessen Bericht und Klassifikation verwenden. Frühere Durchläufe separat zugänglich halten. Eine Zusammenführung ist ausschliesslich als ausdrücklich beauftragte Sample Extension zulässig. Auswahlbedingungen und Version festhalten. Einstufungen bei Bedarf im Chat fachlich erneut prüfen und begründen. Strong kann zu Uncertain und Uncertain zu Weak wechseln. Frühere Tags und Messwerte bleiben nachvollziehbar. Nutzer-Overrides werden nur durch den Nutzer geändert.

## Constrained Swaps

- Erst nach ausreichender Exploration anhand der Daten einschränken. Zunächst breite Grenzen wie Länder gegen Länder und Nichtländer gegen Nichtländer prüfen. Landzahlen aus Exploratory Swaps berücksichtigen, damit eine einzige Landzahl nicht vorschnell festgeschrieben wird.
- Innerhalb der Nichtländer auch schwache Karten solider Kategorien berücksichtigen. Dazu gehören Ramp, Kreaturen, Draw, Protection, Interaction und Finisher. Kandidaten mit guten Werten aus allen Kategorien aufnehmen. Nur bei ausreichender Evidenz enger auf Kategorie oder Funktion begrenzen. Kategorien und Ausschlüsse begründen.
- Zunächst zufällige Mehrfachswaps im eingeschränkten Pool durchführen, solange Wechselwirkungen oder Kandidaten unsicher sind. Danach aussichtsreiche konkrete Ein-gegen-eins-Tausche mit identischer Restliste, gepaarten Seeds, Gegnern und Sitzen prüfen. Unveränderte Vergleichsliste mitführen. Deck-WR-Differenz und Unsicherheit berichten. Kleine Unterschiede bleiben offen.
- Erfolgreiche Tausche zusammen erneut prüfen, da sich Effekte überlagern können. Im Ergebnis alle vorgeschlagenen Änderungen mit bisheriger Karte, Ersatz, Begründung, Messwerten und Unsicherheit auflisten. Jede Änderung erhält Approved oder Rejected durch den Nutzer. Bis zur Entscheidung Pending verwenden. Nur genehmigte Änderungen in die nächste Deckliste übernehmen. Alle getesteten Kandidaten bleiben im Register, auch bei Ausschluss. Keine zusätzliche Simulation nur zum Erzwingen eines Siegers.

## Auswertung und Kontingent

REPORTING.md gilt in beiden Phasen. Vollständige gemeinsame Kartenliste zuerst, sortierbar und mit den dort definierten Farben für bestehende und neue Karten. Drawn-, Played- und T4-WR samt N und Rangsumme, Overall separat, Tutorzugriff separat. Fehlende Werte leer lassen. OUT nur mit Begründung und Ergebnisreferenz. Zusätzlich die drei Tabellen nach Land-, Ramp- und Kreaturenanzahl sowie Variantenübersicht mit Deck-WR und N ausgeben. Unterschiedliche Engine- oder Gegnerkonfigurationen nicht zusammenrechnen.

Python übernimmt Zufallsauswahl, Zählung und Berichte. ChatGPT konzentriert sich auf neue Regeln, auffällige Situationen und Interpretation. Bestehende Daten vor neuen Läufen prüfen. Keine vollständigen Rohlogs in den Chat laden. Zusätzliche Logik nur entwickeln, wenn sie für die Auswertung nötig ist.

## Sample Extension

Eine Sample Extension erweitert auf ausdrückliche Nutzeranweisung die Stichprobe eines benannten früheren Durchlaufs. Sie ist die einzige Ausnahme von der getrennten Auswertung. Dieselbe Deckliste beziehungsweise dasselbe dokumentierte Swap-Auswahlverfahren, Pilot, Kartenregeln, Engine, Gegnerprofile und Gewichte, Sitzverteilung, Szenario, Messdefinitionen und Abbruchregeln müssen übereinstimmen. Neue, bisher nicht verwendete Seeds nutzen. Bei abweichenden Bedingungen einen neuen Durchlauf starten.

Quelllauf, zusätzliche Partien und zusammengeführte N getrennt ausweisen. Jede Partie nur einmal zählen. Die Erweiterung darf 300 Partien pro Variante nur auf direkten Nutzerbefehl überschreiten. Alle anderen neuen Läufe bleiben getrennt, auch bei gleicher Kartenliste. Bestehende Karten erhalten in jedem Bericht ihre eigenen Messwerte und N aus genau diesem Durchlauf.

## Übergänge und Anfragen

- `Stress Test Request` bezeichnet die Anweisung, eine oder mehrere Karten oder Mechaniken unter einer gezielten Belastung zu untersuchen. Sie ist in jeder Phase möglich und ändert die Swap-Phase nicht. Beispiel «Stress Test Request: Removal gegen erhöhte Combo-Belastung». Belastung, Referenz, Kartenbereich und Fragestellung festlegen.
- `Constrained Swaps Transition` bezeichnet die ausdrückliche Entscheidung, von explorativen zu einschränkenden Swaps überzugehen. Wirksame Tags und Nutzer-Overrides bestimmen den erlaubten Pool. Grenzen und Swapzahl dokumentieren. Auf Nutzeranweisung kann erneut exploriert oder zur Exploration zurückgekehrt werden.
- `Stress Impact Report` bezeichnet die gezielte Auswertung eines Stresstests. Er zeigt besonders auffällige positive und negative Karten beim natürlichen Ziehen. Referenz und Stressbedingungen getrennt halten. Siehe REPORTING.md.

## Sequential Swaps

Use this optional step after concrete swap testing when several replacements
may interact. Start from a frozen deck, an ordered shortlist and a declared
bracket, budget and acceptance rule. Use the bounded shortlist and aggregate budget procedure below. A per-arm
maximum is not a target for every arm.

1. Compare the first replacement with the current reference using matched
   seeds, seats and opponents. Count completed games and report limits.
2. Apply the declared rule to the paired deck-WR difference and uncertainty.
   Mark small or uncertain gains as provisional when the rule allows them.
   Rejected or inconclusive swaps leave the reference unchanged.
3. Carry only accepted swaps into the next reference. Test the next candidate
   against that reference. Record the before/after deck hashes, order, result,
   uncertainty, decision and cumulative changes.
4. Test the final combination against the original reference on fresh paired
   seeds. Step gains cannot be added as independent effects. If the combination
   disappoints, review interactions and consider repeating the sequence in a
   documented order. Return removed cards to the candidate pool with history.

A test reference is provisional until the user approves a change to the active
deck. Do not silently start a new run or change the user’s deck.

## Next Step Recommendation

End every report with the two or three most useful standardized workflow
steps, ranked with one recommendation and a short reason grounded in the
results. State the reference deck, candidate pool and relevant budget or missing
evidence. Offer only steps that can change a decision. The user may select a
step, pause or finish. No simulation starts automatically.

Use the following guidance to select steps, including repeats when justified.

| Step | When to suggest it |
|---|---|
| Exploratory Swaps | New or substantially changed pool without sufficient coverage |
| Repeated Exploratory Swaps | A targeted pool still has missing or ambiguous evidence |
| Full-pool Exploratory Swaps | After accepted swaps or a changed baseline, when the full pool needs re-evaluation; retain the earlier cohort separately |
| Constrained Swaps | A qualified pool is ready for controlled replacement tests |
| Sequential Swaps | Several promising replacements may interact |
| Repeat Sequential Swaps | A changed reference, failed combined test or ordering effects warrant a new documented sequence |
| Review Proposed Swaps | Evidence is ready for the user to approve or reject deck changes |
| Sample Extension | More data on an explicitly compatible prior run could change a decision |
| Stress Test Request | A specific mechanic or pressure condition remains unresolved |

A full-pool repeat is a new cohort when the baseline changes. After a
successful sequence, suggest full-pool exploration from the proposed new
baseline if remaining candidates could change value. After a failed combined
test, suggest reviewing the sequence and testing the decisive interaction.
Avoid repeating tests solely because a report has been completed.

## Qualitative Plausibilitätsprüfung

Vor jeder Next Step Recommendation für auffällige Karten die erwartete Wirkung anhand von Kartentext, Deckplan und typischen Einsatzbedingungen in einem kurzen Satz formulieren. Diese Erwartung unabhängig von den Messergebnissen bilden. Anschliessend Drawn WR, Played WR und T4 WR samt jeweiligem N gemeinsam mit der Erwartung vergleichen. Fehlende oder kleine Stichproben und situative Einsatzbedingungen berücksichtigen. Abweichungen kurz benennen und für die Empfehlung nutzen. Hohe Played WR kann beispielsweise die Auswahl günstiger Spielsituationen widerspiegeln. Keine Kartenwirkung allein aus den drei WRs ableiten.

Bei tiefer Drawn WR und hoher Played WR mit kleinem Played-N zunächst eine Sample Extension empfehlen, wenn identische Testbedingungen und neue Seeds möglich sind. T4 WR und ihr N ebenfalls prüfen. Bei ausreichend grossem N die Differenz als prüfbedürftige Auffälligkeit nennen und anhand der Einsatzbedingungen einordnen. Auch eine stabile Differenz kann entstehen, weil die Karte überwiegend aus einer günstigen Position gespielt wird. Bei Bedarf gezielte Spielsituationen oder einen kontrollierten Austausch prüfen. Keine feste Signifikanz allein aus den drei WRs ableiten.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.

## Game Changer swaps

Use the dated official Game Changer list and Commander colour identity and
legality to build the eligible pool. For later individual swaps enforce at most six GCs and the B4
permanent-fast-mana limit of three. These limits do not apply to exploratory high tests. Record the source and card-rule readiness
separately. Never treat an unimplemented card as a valid simulation.

For Aragorn, `projects/aragorn/tests/run_gc_swap.py` replaces each incumbent
GC in turn with each candidate after all candidates are implemented, using matched seed positions per
slot. The reference is simulated once per seed. Report paired deck-WR changes
per slot and pooled across balanced GC slots. Keep technical limits separate.
The pool manifest lists pending rules. The runner stops before simulation
while any candidate remains unimplemented. No results are imputed.

Run and report commands are documented in the GC result README. No test
changes the active deck automatically.

## Implementierung vor Tests

Für die ausführbare Kartenprüfung gilt [POOL_WORKFLOW.md](POOL_WORKFLOW.md).


## Landgeschützte kombinierte Hochtests für Aragorn

Diese ausdrücklich gewählte Variante verwendet den vollständigen deduplizierten Pool aus Testboard und farblich zulässigen Game Changern ausserhalb des Maindecks. Keine Rangfilter. Die GC-Anzahl und die Fast-Mana-Anzahl werden in diesem Hochtest weder begrenzt noch zur Auswahl verwendet. Die Grenzen gelten wieder bei späteren individuellen Swaps. Farbidentität, Singleton, 99 Karten und die exakte Anzahl landfähiger Karten bleiben erhalten. MDFCs zählen gemäss der dokumentierten Landklassifikation einmal.

Länder können gegen Länder getauscht werden. Die Zufallsauswahl ist gleichverteilt über alle zulässigen Paare aus gleich grossen Entnahme- und Zugabemengen mit gleicher Landanzahl. Die Zahl der getauschten Länder wird entsprechend der Anzahl möglicher Kombinationen gezogen. Danach werden die Karten innerhalb der Gruppen zufällig ausgewählt. Es gibt keine festen Kartenpaare.

Für den aktuellen Pool beträgt der Startwert acht Swaps je Seite. Zunächst 120 Varianten mit 40 Partien gegen B4 und den etablierten Gegnergewichten planen. Dies sind 4 800 Partien insgesamt, maximal 300 pro Variante. Die Abdeckung pro Karte prüfen und bei Bedarf weitere Varianten separat kennzeichnen. Die Planung allein erzeugt keine Messergebnisse.

Der Runner liegt unter `projects/aragorn/tests/run_combined_exploratory.py`. Mit `--plan-only` kann die Auswahl ohne Partien erstellt werden. Ohne diesen Schalter stoppt der Vorabcheck bei noch offenen Karten. Erst nach Implementierung und Regeltests aller Karten den Lauf starten. Ergebnisse gemäss [Reporting](REPORTING.md) und [GitHub Pages](GITHUB_PAGES.md) veröffentlichen.

## Rotating exploratory sampling

Als optionale Explorationsmethode können einzelne Testboard-Karten nach drei
oder vier natürlichen Drawn-Beobachtungen je Besuch ausgetauscht werden.
Die Partie endet vor jeder Änderung. Die Karte kehrt in den Auswahlpool zurück,
bis sie insgesamt Drawn N ≥ 100 und T4 N ≥ 40 erreicht. Played wird separat
erfasst. Die Auswahl verwendet keine Siege oder Verluste. Mainboard-Entnahmen
werden bei einem neuen Besuch zufällig neu gewählt. Die Landanzahl bleibt
konstant, Game-Changer-Limits gelten in der Exploration nicht.

Der Aragorn-Runner führt höchstens die eingestellte Anzahl aktiver Swaps.
Bereits gestartete Partien behalten ihre Liste und können den Besuch über
die Zielzahl hinaus verlängern. Mainboard-Entnahmen werden protokolliert.
Für Schlussfolgerungen über einzelne Ersetzungen ist weitere Evidenz nötig.
Vergleiche mit früheren Kohorten bleiben getrennt und berücksichtigen
Stichprobengrösse, Kartenabdeckung und die Abweichung der Testbedingungen.

## Block threshold pilot

Beim blockweisen Verfahren wird das Originaldeck nach jedem Block wiederhergestellt. Die Blockgrenze bezieht sich auf den Durchschnitt natürlicher Drawn-Beobachtungen der eingewechselten Karten. Einzelne Karten können darunter liegen. Gesamtziele bleiben Drawn N ≥ 100 und T4 N ≥ 40. Ein Block endet spätestens nach 300 Partien, ein Lauf am dokumentierten Gesamtlimit. Bei fehlender Abdeckung diese ausweisen und bei Bedarf ausdrücklich erweitern. Keine Auswahl nach bisheriger Winrate.

Der Aragorn-Pilot vom 27.12.2026 vergleicht die Grenzen 2, 4, 8 und 16 bei gleichem Budget. Der Pilot allein belegt kein Optimum. Die Pilotdaten belegen kein statistisches Optimum. Die Swapzahl folgt der Tabelle unter Exploratory Swaps. Kleine Pools dürfen nicht vollständig in jedem Block eingewechselt werden, wenn dadurch die Vergleichsvariation entfällt.

## Bevorzugte Blockgrenze

Auf Nutzerentscheidung beträgt der bevorzugte Startwert für blockweise
Exploratory Swaps durchschnittlich zwei natürliche Drawn-Beobachtungen je
eingewechselter Karte. Nach jedem Block das Originaldeck wiederherstellen.
Die Gesamtbeobachtungen bleiben erhalten. Die Swapzahl folgt der Tabelle oben,
bei sehr kleinen Pools höchstens ungefähr der Hälfte des Testboards
(mindestens eine Karte). Für landgeschützte Hochtests gilt die dokumentierte
Landregel. Unterrepräsentierte Karten zufällig bevorzugen und übrige Plätze
zufällig auffüllen. Die Auswahl darf keine Winrates verwenden.

Der Lauf endet, wenn alle Testboard-Karten Drawn N ≥ 100 und T4 N ≥ 40
erreichen, oder am dokumentierten Spielelimit. Einzelne Blöcke sind auf 300
Partien begrenzt. Unterdeckung offen ausweisen. Die Durchschnittsgrenze kann
durch parallele Partien überschritten werden. Aragorn verwendet
`projects/aragorn/tests/run_block_exploratory.py`. Frühere Läufe bleiben
getrennt.

## In- und Out-Entscheidungen

Die gleiche Wettbewerbsfrage gilt für Mainboard und Testboard. Bei
Out-Empfehlungen Rollenabdeckung, Alternativen und tatsächliche
Entnahmebeobachtungen prüfen. Ein hoher Drawn-N allein belegt keinen
Austauscheffekt. Vorschläge bleiben bis zur Nutzerfreigabe unverbindlich.
Nutzer-Overrides bleiben erhalten.

Bei einem qualifizierten Pool ist dessen versioniertes Auswahlmanifest für
folgende Läufe zu verwenden. Bei Aragorn ist dies
`projects/aragorn/qualified_pool_b4.json`. Historische Vollpools bleiben
erhalten. Ein erneutes Einbeziehen von OUT-Karten setzt eine neue begründete
Qualifikation oder einen Nutzer-Override voraus.

## Swap Signal Review

Use [Swap Signal Review](SWAP_SIGNAL_REVIEW.md) to reassess Strong swapboard
cards against all three metrics. Keep high-performing cards Strong even when
situational. Seek confirmation only for the few strategically important
borderline cards described in the procedure. The mainboard remains unchanged
unless explicitly included.

## Review Swaps

Use [Review Swaps](REVIEW_SWAPS.md) for the complete before/retest/after
workflow. Swap Signal Review is its final qualification step.

## Resource limits and shortlist gate

Before any statistical swap run, including land and mana tests, prepare a
plan from existing compatible results and card roles. Identify promising IN
and weak or replaceable OUT candidates together. Normally shortlist 3–5 per
side where available. Respect protected cards, legal deck construction and
user overrides. Record reasons and uncertainties. Do not start a new search
when existing evidence already answers the decision.

1. Enumerate legal one-for-one pairs within the shortlist. Use a bounded
   matrix so each promising IN and OUT can be compared across alternatives.
   Exclude redundant or infeasible pairs with reasons. Do not enumerate
   every possible multi-card combination.
2. Plan a shared reference and matched seeds, seats and opponents. Reuse
   reference results within the same compatible seed schedule. Start with
   a small screen, normally 30–50 games per arm. Inspect paired deck wins,
   uncertainty, role coverage and relevant behaviour. Small differences
   are provisional. Do not treat a screen as confirmation.
3. Confirm only decision-relevant finalists, normally up to 300 games per
   arm in total. Reuse compatible screen games where declared. Test a
   small combined reference on fresh seeds only if interactions could change
   the decision. Use Sequential Swaps for ordering effects when needed,
   rather than repeating a full matrix at every step.
4. Before execution record the number of arms, games per arm, reference
   reuse, confirmation and combination reserves, maximum total simulated
   games and expected runtime from a small pilot. The autonomous aggregate
   ceiling is 5,000 games per assignment, including pilots, references,
   confirmations, retries and parallel jobs. This is a ceiling, not a
   target. Large projects may use at most 20,000 total only on direct user
   authorisation of the larger budget. N > 300 per variant is forbidden
   without a direct user command for that run, including N1000 and sample
   extensions. A larger aggregate budget does not authorise N > 300.
   If the plan exceeds the authorised ceiling, narrow the plan or ask
   before launching. Do not silently restart a new budget in a next step.
5. Enforce the ceiling in the runner where supported. Track actual games
   across all jobs and stop scheduling before the cap. Stop early when
   evidence cannot change a decision, results are inconclusive within
   budget, or a technical issue appears. Report limits and untested
   candidates. Never run for hours unattended merely to force a winner.
6. Report planned versus actual games, elapsed time, reference reuse,
   completed and failed games, candidate selection, pair matrix, uncertainty
   and remaining budget. Record a decision before any further run.

## Land tests: include fetch access

For land tests, Drawn, Played and T4 include the fetched target when it
actually enters the battlefield through a fetch. This is an effective
land-access convention. The fetch land itself keeps its own observations.
Count each land at most once per game per metric, even if it was also
naturally drawn or played directly. Failed searches do not count.

T4 includes a successful fetch through the end of the pilot's fourth turn.
A later fetch contributes to Drawn and Played only. Keep natural access and
fetch access distinguishable in the raw data. Apply the same definition to
all compatible reference and variant games. Do not change nonland metrics.
Historical summaries without fetch events cannot be retroactively converted.
