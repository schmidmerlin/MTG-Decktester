# Zurgo: Tutorentscheidungen nach Spielsituation

## Datengrundlage

Verwendet werden die korrigierten Kartenwerte aus
`results/2026-12-31-b4-tutor-review/cards.csv`. Die Werte stammen aus
1'500 gültigen B4-Swap-Partien mit unterschiedlichen Listen. Played umfasst
gewirkte bzw. gespielte Karten, einschliesslich direkter Tutorzugriffe aufs
Spielfeld. Ein Tutor auf die Hand allein zählt nicht als Played.

| Karte | Played-Siege / N | WR |
|---|---:|---:|
| Blade Historian | 42/57 | 73,7% |
| Battle Angels of Tyr | 78/112 | 69,6% |
| Aurelia, the Warleader | 25/38 | 65,8% |
| Adeline, Resplendent Cathar | 54/93 | 58,1% |
| Caesar, Legion's Emperor | 38/68 | 55,9% |
| Pitiless Plunderer | 83/151 | 55,0% |
| Anim Pakal, Thousandth Moon | 44/82 | 53,7% |
| Flawless Maneuver | 38/73 | 52,1% |
| Karlach, Fury of Avernus | 42/95 | 44,2% |

Played ist eine bedingte Beobachtung. Insbesondere Finisher werden häufig
aus einer bereits guten Position gewirkt. Die Werte dienen deshalb als
geschrumpfter, begrenzter Zusatz zur Spielsituation. Sie belegen keinen
isolierten Karteneffekt. Auch Karten, die während eines Swaps nicht im
Referenzdeck waren, werden durch die Kandidatenliste und die legalen
Bibliotheksziele begrenzt.

## Entscheidung

- Bei knapper Manaentwicklung bekommen fehlende Länder und Ramp Vorrang.
  Ein vorhandenes Land in der Hand und Topdeck-Verzögerung werden berücksichtigt.
- Bei kleinem Board werden Adeline, Caesar, Anim Pakal und andere
  Token-Produzenten bevorzugt. Ist eine solche Karte bereits spielbar auf
  der Hand, kann ein ergänzender Finisher oder Schutz wertvoller sein.
- Bei vorhandener Angriffsbasis steigen Blade Historian, Aurelia und
  Karlach auf. Zusätzliche Kampfphasen setzen die jeweiligen Angriffe voraus.
- Bei breitem Board steigt Schutz. Flawless Maneuver kann mit kontrolliertem
  Zurgo kostenlos gewirkt werden. Teferi's Protection ist besonders für
  einen drohenden Verlust des Boards oder Lebens wichtig und benötigt Mana.
- Mit Zurgo und einem Token-Produzenten wird ein fehlender Opferausgang
  aufgewertet. Für einen Kartenzug muss ein Token das Spielfeld verlassen,
  während er angreift. Ein gewöhnliches Opfer im Endsegment löst bei einem
  nicht mehr angreifenden Token stattdessen den Lebensverlust aus.
- Removal wird bei legalen Zielen aufgewertet. Vorhandene Handkarten und
  Permanents reduzieren redundante Tutorziele. Skullclamp bleibt situativ.
- Demonic Tutor, Diabolic Intent und Gamble liefern auf die Hand.
  Vampiric Tutor und Enlightened Tutor legen oben auf die Bibliothek.
  Die Auswahl berücksichtigt den zusätzlichen Draw-Schritt und die
  bisherigen Farb-, Mana- und Opferprüfungen.

Die Auswahl ist eine Heuristik. Die verfügbare Mana-Gesamtmenge dient bei
der Zielbewertung als Näherung, die tatsächliche Zahlung prüft der
bestehende Cast-Pfad. Eine vollständige Vorausplanung mehrerer Züge oder
eine neue allgemeine Kampfsimulation ist nicht enthalten. Die vorhandene
Opfer- und Kampflogik bleibt unverändert.

## Prüfung

Deterministische Tests in `tutor_review_tests.py` prüfen Entwicklung vor
Finisher, Ergänzung zur Hand, Opferausgang mit Zurgo, kostenlosen Schutz
sowie bisherige Tutor-Kosten und Zugriffsprovenienz. Es wurden keine neuen
statistischen Partien durchgeführt. Die historischen WR bleiben unverändert.

## Planung vor und nach dem Tutor

Der Zurgo-Tutor-Pilot prüft vor dem Einsatz zusätzlich, ob der Tutor
gegenüber einer bereits verfügbaren Entwicklung sinnvoll ist. Er plant
mit den sichtbaren Handkarten, dem Board und dem tatsächlich bezahlbaren
Farbmana nach den Tutorkosten. Bestehende Schutzreserven bleiben
berücksichtigt. Topdeck-Tutoren planen konservativ mit dem nächsten
eigenen Zug und ohne einen zusätzlichen Landdrop. Diabolic Intent
berücksichtigt die Opferkosten, Gamble ein fehlendes Abwurfpufferblatt.

Bei der Auflösung wird das Ziel anhand des dann aktuellen Zustands
erneut gewählt. Der Pilot priorisiert ein tatsächlich erhaltenes Ziel
bei den folgenden legalen Spielentscheidungen. Der Log enthält den
Planungshorizont `now`, `reserve`, `next_turn` oder `unavailable`.

Die Vorschau nimmt keine unbekannten zukünftigen Karten vorweg und
simuliert keine vollständige Zugfolge. Zusätzliche Kartenzüge in diesem
Zug werden für Topdeck-Tutoren noch nicht vorausgesagt. Die Zielsuche
prüft bis zu 16 strategisch priorisierte Kandidaten auf die
Manafolge. Gegnerreaktionen und zufällige Abwürfe können den Plan ändern.

Gezielte Tests stehen in `tutor_planning_tests.py`. Für diese Änderung
wurden keine statistischen Deckläufe gestartet.

## Whitelist update

The active policy now filters every tutor candidate through
`tutor_targets.TUTOR_TARGETS` before ranking. Arabella is included with
proactive plays, Phyrexian Altar with sacrifice outlets, and Anim Pakal
is excluded. Older examples mentioning Anim Pakal as a tutor target are
historical. Ordinary casting remains unchanged. No statistical rerun was
requested or performed.


## High-played-WR whitelist

The current list is in `tutor_targets.TUTOR_TARGETS`. The review uses
the Played WR from the 2026-12-31 B4 whitelist retest, excludes ramp and
mana-producing sacrifice outlets, and removes targets below 40% with
at least 20 plays. Dawn’s Truce and Goblin Bombardment were subsequently excluded by user instruction. See
`tutor_target_review.csv` for all decisions and counts. Earlier target
examples and results are historical. The existing scoring priors are unchanged.

## Priority revision

The active policy in `tutor_review_rules.py` now scores the nine targets by
visible board, hand, mana, combat base and protection already held. The
previous unconditional development bonus for Arabella and the wide-board
protection bonus were replaced. The planner recognises free Flawless with
Zurgo and declines low-value tutor plans. The whitelist is unchanged.
Deterministic scenario checks are in `tutor_priority_tests.py`. Earlier
statistical results predate this revision.
