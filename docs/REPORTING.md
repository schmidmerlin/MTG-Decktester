# Berichtskonventionen

Alle Karten zuerst in einer gemeinsamen sortierbaren Tabelle, Kategorien danach optional. Alle geeigneten Spiele der angegebenen, kompatiblen Testkohorte verwenden; keine baseline-exklusiven Kartenwerte. Unterschiedliche Engine-/Gegnerkonfigurationen getrennt halten. Registrierung und Befunde nicht löschen. CSV enthält dieselben Daten wie HTML, einschliesslich Karten ohne ausreichende Beobachtungen.

## Drei Indizes und Ranking
Für jede Karte c und jeden der drei Indizes m gilt

```text
WR_m(c) = Siege in gültigen Spielen mit Bedingung m für c
          / Anzahl gültiger Spiele mit Bedingung m für c
```

Jede Partie zählt pro Karte und Bedingung höchstens einmal. N ist der
jeweilige Nenner. Bei N = 0 bleiben WR und Intervall leer. Siege, N und
95%-Wilson-Intervall je Index ausweisen. Alle geeigneten Partien derselben
kompatiblen Kohorte mit der Karte in der jeweiligen Startdeckliste
verwenden, auch aus unterschiedlichen Swap-Varianten. Keine ausschliessliche
Auswertung der Baseline.

1. **WR Drawn**: Karte in der behaltenen Starthand oder natürlich gezogen.
   Zurückgemischte Mulligan-Karten und direkter Tutorzugriff zählen nicht
   als natürliche Draws.
2. **WR Played**: Karte tatsächlich gewirkt oder als Land gespielt. Auch
   gecounterte Spells zählen. Eine über Tutorzugriff gespielte Karte zählt
   hier ebenfalls. Wiederholtes Spielen erhöht N nicht. Die Kennzahl
   beschreibt beobachtete Spielentscheidungen und keinen isolierten
   kausalen Karteneffekt.
3. **WR Drawn until end of T4**: Karte in der behaltenen Starthand oder
   natürlich gezogen bis einschliesslich Ende des eigenen vierten Zuges.
   Der eigene Zug ist massgeblich, nicht die globale Runde. Ausspielen ist
   keine Voraussetzung. Endet die Partie früher, zählen nur tatsächlich
   beobachtete natürliche Zugriffe. Keine hypothetischen Draws ergänzen.

Für alle drei Indizes gelten Remis als gültige Spiele ohne Sieg.
Technische Abbrüche sowie Zeit- und Rundenlimits getrennt ausweisen und aus
den WR-Nennern ausschliessen. Commander aus Drawn und T4 ausschliessen.
Tutorzugriffe separat erfassen, sofern verfügbar.

Je Index absteigend nach WR reihen. Gleichstände erhalten denselben Wettbewerbsrang: 1, 1, 3. Rank sum = Drawn rank + Played rank + T4 rank; kleiner ist besser. Gleichstände der Summe bleiben Gleichstände; alphabetische Reihenfolge nur zur Anzeige. Ränge nur innerhalb derselben angegebenen Kohorte. Mindest-N des übernommenen v06-Verfahrens: 20 je Index (nur explorativ, kein Zuverlässigkeitsnachweis). Fehlt ein Einzelrang, bleibt die Rangsumme leer. Commander hat keinen Drawn-/T4-Rang. Kein Ersatz fehlender Werte durch Null.

Overall WR: alle gültigen Spiele mit der Karte in der getesteten Deckliste, unabhängig vom Ziehen/Spielen. Karten auf dem Testboard ohne Einsatz haben keine WR. Globalen Deck-WR separat ausweisen. Nicht mit durchschnittlichen Karten-WRs verwechseln.

Tutored WR separat mit N und Ziel erfassen; sofern vorhanden Tutorname, Manaaufwand und Zugfenster 1–3/4–6/7–9/10+ ergänzen. Nicht höhere Zugriffshäufigkeit als stärkeren Karteneffekt werten. Pressure WR verwendet das beim natürlichen Ziehen aufgezeichnete Flag, niemals rückblickend den Ausgang. Avg winning turn when drawn umfasst nur Siege mit natürlichem Zugriff. Kein Loss-Bonus und keine Winrate-Gewichtung. Frühere gewichtete Kennzahlen nur mit expliziter, versionierter Definition und separat; für diesen Import nicht erfunden.

Remis sind keine Siege, bleiben im Nenner gültiger Spiele. Technische Abbrüche separat zählen und aus WR ausschliessen. Ein Zeit-/Rundenlimit ist nicht automatisch ein regelbedingtes Remis; gesondert protokollieren und standardmässig als unvollständig ausschliessen. Für Aragorn-Tests ist dessen Ausscheiden eine Niederlage; Gegnerkalibrierung spielt den Pod zu Ende.

## Farben
Kategorie bestimmt den Farbton, Herkunft dessen Helligkeit. Vergleichsanker immer explizit nennen (Import: v06-Liste). Herkunft ist unabhängig von aktiv/ausgeschlossen.

| Kategorie | Bestehend | Neu gegenüber Anker |
|---|---|---|
| Länder | #E5E7EB | #B8C0CC |
| Mana/Ramp | #D5EAD6 | #93C59A |
| Interaction/Protection | #E7DDF3 | #BA9FD5 |
| Kreaturen | #FFF1D6 | #E7C280 |
| Utility | #DCE9F4 | #9BBFDF |
| Commander | #FFE3AC | #E5BA63 |

Zusätzlich Origin=existing/new und Status als Text. OUT-Karten grau (#EEEEEE, Text #555555) mit sichtbarer Begründung/Evidenz, nie entfernen. Statusfilter darf die vollständige Liste nicht ersetzen. Lesbarer dunkler Text; Farbe ist nie die einzige Information. Leere Vorlage enthält keine erfundenen Beispielmesswerte. Neue Berichte sollen Tabellen sortierbar machen; die leere HTML-Datei definiert nur Struktur und Farben.


## Standardansicht für Sideboard-Swaps

Die gemeinsame Liste enthält alle in der Kohorte getesteten Karten aus Main und Sideboard. Herkunft bezieht sich auf die unveränderte Referenzliste. Beim Bericht `--baseline` mit der Referenzdatei angeben. Unterstützt werden Lab-JSON und das Projektformat deck.txt. Ohne Referenz bleibt unbekannte Herkunft als Unbekannt sichtbar.

Standardmässig erscheinen Karte, Herkunft, Drawn WR und N, Played WR und N, T4 WR und N sowie Rangsumme. Vorhandene Tags werden ebenfalls gezeigt. Alle sichtbaren Spalten lassen sich durch Anklicken auf- und absteigend sortieren. Fehlende Werte stehen am Ende. Suche filtert die Anzeige ohne Daten zu löschen.

Details blenden Kategorie, In-Deck-Werte, Konfidenzgrenzen und das relative Ergebnis, sofern vorhanden, ein. Einzelränge und weitere Diagnostik bleiben in CSV/JSON. In-Deck-Werte beziehen sich bei Swaps nur auf Partien mit der Karte in der Liste. CSV und JSON enthalten die vollständigen Daten. Die Deckzusammensetzung wird bei variierenden Anzahlen als sortierbare Tabelle angeboten. Bei fester Anzahl bleibt sie im JSON.

Die Herkunftsfarben unterscheiden Referenzkarten von neu aufgenommenen Karten. Main und Sideboard bezeichnen die Herkunft, die Karte kann in einzelnen Varianten ein- oder ausgebaut sein. Die Referenzliste und die tatsächlich getesteten Varianten müssen getrennt dokumentiert bleiben.

## Bracket Contrast

Für [Bracket Contrast](BRACKET_CONTRAST.md) gilt je Drawn, Played und T4: standardisierter Effekt = (Karten-WR − Deck-WR des Brackets) / Stichproben-SD der geeigneten Karteneffekte dieses Brackets und dieser Kennzahl. Abs. = |B3 std. − B4 std.|. Die Rangsumme addiert die drei absteigenden Kontrastränge. Diese Rangsumme ist von der normalen WR-Rangsumme zu unterscheiden.

[Stress Impact Reports](STRESS_TESTS.md) zeigen nur auffällige Karten beim natürlichen Ziehen. Referenz und Stress getrennt ausweisen; die vollständige Datengrundlage bleibt erhalten. Fehlende oder unzureichende Beobachtungen nicht als null behandeln.

## HTML-Layout

Alle Berichte verwenden das Desktop-Layout. Keine mobilen Viewport-Vorgaben, Breakpoints oder responsiven Tabellenumstellungen hinzufügen. Textaufblähung auf Mobilgeräten wird per CSS deaktiviert. Die Seite wächst mit der Tabellenbreite. Horizontales Scrollen erfolgt bei Bedarf auf Seitenebene. Keine maximale Inhaltsbreite oder begrenzte Scrollbox verwenden.


## Veröffentlichung

Neue HTML-Berichte gemäss [GitHub-Pages-Anleitung](GITHUB_PAGES.md) veröffentlichen. Den geprüften Pages-Link im Ergebnis und im Chat angeben. Bei blockierter Veröffentlichung den Grund und den Quellenlink nennen.

## Card inspection

New HTML reports use `tools/card_inspect.py` for a shared card inspector.
Select a card to see available WRs, N, Wilson intervals, ranks, first-access
sources and recorded draw ordinals. Missing data stays blank. The Scryfall
image loads only when the card is inspected. Cached image URLs are preferred,
with an exact-name image request as fallback. Images require network access.
Single-bracket reports use `tools/single_bracket_view.py`; bracket contrast
and exploratory swap generators also attach the inspector.

## Rotierende Exploration

Drawn, Played und T4 werden pro Karte über ihre Besuche innerhalb derselben
Kohorte zusammengefasst. Die Auswahlhistorie, Spielzahl, Besuchsschwelle und
Anzahl unterschiedlicher Decklisten gehören zur Laufdokumentation.
Vergleiche mit fixen Varianten zeigen zusätzlich eine gleich grosse,
variantenweise gezogene Teilstichprobe und eine getrennte Referenz.
Qualitative Einstufung und Situationality bleiben separat von den drei
statistischen Kennzahlen. Eine geringe Stichprobe oder fehlende Variation
erlaubt keine belastbare Einzelkartenwirkung.

## Qualitative Kartenbewertung

Die kombinierte Liste zeigt den im Chat aus Deckkontext und Messwerten
festgelegten qualitativen Tag und seine Begründung. High Situationality separat anzeigen. Drawn, Played, T4,
Stichproben und Rangsumme bleiben als Messwerte sichtbar. Frühere Modell-Tags
klar als historische Diagnostik kennzeichnen. Nutzer-Overrides getrennt
speichern und anzeigen.


## Wettbewerbsorientierte Qualifikation

Genau Strong, Uncertain und Weak verwenden. Uncertain braucht eine konkrete
entscheidungsrelevante offene Frage. Weak bedeutet mangelnde Konkurrenzfähigkeit
für diesen Pool und wird mit # OUT, Begründung und Ergebnisreferenz registriert.
Keine festen Quoten erzwingen. High Situationality und Nutzer-Overrides bleiben
separate Felder. Drawn, Played und T4 samt N, Rangsumme und Rollenbegründung
gemeinsam beurteilen. Bei einer Neubewertung vollständige und eingeschränkte
Kohorten getrennt ausweisen. Keine zusätzlichen Simulationen allein zum
Erzwingen eines Tags starten. Veröffentlichung gemäss GITHUB_PAGES.md.

## Reusable single-bracket report shell

Use [templates/report_empty.html](../templates/report_empty.html) as the
canonical empty shell for single-bracket reports. It follows the constrained
B4 report layout, including the full sortable table, search, bracket filter,
desktop layout and card inspector with Scryfall images and interval graphs.
The shell contains no card measurements. Keep optional composition and
comparison sections when data exists. Bracket Contrast retains its separate
two-bracket layout.

Generate a report from a result folder with

```sh
python3 tools/render_report_shell.py --run projects/aragorn/results/RUN_ID   --bracket B4 --title "Aragorn · B4" --out projects/aragorn/results/RUN_ID/report.html
```

The renderer reads cards.csv and summary.json, plus sources.csv and
composition.csv when available. Assessment columns are populated only when
present. Missing measurements stay blank. The shared single-bracket builder
and constrained report packager use this shell. Publish the resulting report
and its linked public files according to [GitHub Pages](GITHUB_PAGES.md).

## Post-test signal review

For a Swap Signal Review, use the sequence in [SWAP_SIGNAL_REVIEW.md](SWAP_SIGNAL_REVIEW.md).
The complete table must show current tags, reasons and all available metrics.
Keep full and restricted cohorts separate. Include the previous tags, user
overrides and pending confirmations in the linked review data. Publish the
shared HTML shell and verify the Pages deployment.

The complete [Review Swaps](REVIEW_SWAPS.md) report includes pre-retest
tags, retest outcomes and all tested swap sets, followed by qualification
changes, overrides and approved or rejected replacements.

## Review Swaps outputs

The primary user output is the interactive HTML report. The inspector data is
embedded in the page. CSV and JSON are used by the Python report and review
pipeline, and do not update a published page automatically. Keep run
configuration, selections, measurements and overrides in the repository.
Optional public exports can be reduced only after checking their consumers
and removing broken links. Preserve existing report links and historical data.
See [Review Swaps](REVIEW_SWAPS.md) for the complete workflow.

For every completed test, follow [GitHub Pages](GITHUB_PAGES.md). Include the verified rendered URL in the chat and result summary, or the source link and publication status when deployment is pending.

## Automated report validation

The exploratory reporter runs `tools/report_validation.py` before publication.
It rejects missing cards, missing metrics or standard columns, inconsistent
counts, intervals and rank sums, and missing report dependencies. For adaptive
exploration, validate the actual candidate coverage against 100 Drawn / 40 T4
before marking the cohort complete. Paired supplementary arms may have lower
coverage and must show this explicitly. Technical limits remain separate from
completed games. A validation pass does not certify the accuracy of the pilot.

## GitHub Pages deployment check

After publishing a report to `main`, perform the empty-push refresh described
in [GitHub Pages](GITHUB_PAGES.md) to avoid the observed 404. An empty commit
may not trigger the path-filtered workflow. If no run starts, dispatch the
Pages workflow on `main` manually. Verify the rendered report URL before
sharing it and report any remaining deployment failure.

## Next step recommendations

End every report with a short, result-driven recommendation using the
standard names in [Swap Tests](SWAP_TESTS.md). Rank two or three useful
options and mark the preferred one. Explain what decision each could change,
which reference and pool it uses, and the relevant budget or evidence gap.

Consider the workflow again after every report. A changed baseline can justify
Full-pool Exploratory Swaps. Promising replacements can justify Sequential
Swaps. A failed combination or changed ordering can justify Repeat Sequential
Swaps. A validated combination can go to Review Proposed Swaps. Include
Sample Extension only for an explicitly compatible run. Offer pause or finish
when further testing is unlikely to change a decision. Do not start a run
automatically or repeat the same menu regardless of results.

For Sequential Swaps report the ordered replacements, reference hashes,
paired wins and valid N per arm, WR differences with uncertainty, limits,
decisions, cumulative reference and final combined validation. Keep
provisional test references separate from approved deck changes.

## Simulation budget and swap selection

Every swap report includes the IN and OUT shortlists and their reasons,
tested and untested pairs, the shared reference, seed schedule, games per
arm, total planned and actual games, retries, elapsed time and remaining
budget. Separate screening from confirmation and combined tests. Explain
why further tests could change a decision. Follow the budget and stopping
rules in [Swap Tests](SWAP_TESTS.md). Do not report only the winning pair.

## Budget compliance

Im Plan und Bericht getrennt ausweisen, ob N pro Variante höchstens 300
beträgt und wie viele Partien der gesamte Auftrag verbraucht. Mehr als
300 pro Variante nur mit direktem Nutzerbefehl für diesen Lauf. Autonom
höchstens 5'000 Partien insgesamt, bei ausdrücklich genehmigten grossen
Projekten höchstens 20'000. Auftrag und Freigabe dokumentieren.

## Landtests mit Fetchlands

Bei Landtests enthalten WR Drawn und WR Played zusätzlich die erfolgreich
über Fetchlands ins Spiel gebrachten Zielländer. WR T4 enthält diese
Zugriffe bis Ende des eigenen vierten Zuges. Pro Partie und Land zählt jede
Kennzahl höchstens einmal. Die Fetch-Karte und ihr Ziel werden jeweils
unter ihrem eigenen Namen erfasst. Die drei Kennzahlen sind in diesem
Sonderfall inklusive Fetch-Zugriff zu beschriften. Natürliche Draws bleiben
in den Rohdaten separat nachvollziehbar. Andere Decktests behalten ihre
bisherigen Definitionen. Alte aggregierte Berichte ohne Fetch-Ereignisse
bleiben unverändert.

## Access provenance is intentional

Keep natural Drawn, actual Played, tutor access and fetch access traceable.
A direct tutor to hand and a topdeck tutor followed by an actual draw are
both tutor access. Record the source and mode; a search without a received
card is not a tutor draw. Do not count a tutored card as a natural draw.
Played includes a card actually cast or played regardless of its access
source. Preserve source information for recursion, impulse access and
other zone changes where available. Do not infer a natural draw from a
zone change alone.

Land tests explicitly include successfully fetched lands in Drawn, Played
and T4 through the end of the pilot's fourth turn. This land-only convention
is documented in SWAP_TESTS.md. Keep natural and fetch access distinguishable.
Do not apply it to nonland cards. Count each card at most once per game
per metric. Preserve historical cohort definitions and label missing
provenance rather than inventing data.
