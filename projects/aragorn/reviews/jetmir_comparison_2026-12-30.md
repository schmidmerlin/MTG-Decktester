# Jetmir und Aragorn – Vergleich nach Reset

Stand 30.12.2026. Vergleich mit projects/aragorn/deck.txt auf main. Die Hauptliste bleibt unverändert. Frühere Bewertungen sind verworfen.

## Ergebnis

Beide Decks nutzen Kreaturen, Token und Combat. Jetmir erreicht durch viele Kreaturen einen unmittelbaren globalen Bonus. Aragorn erzeugt beim Wirken farbiger Zauber zusätzlichen Wert und Tempo. Die Jetmir-Liste legt mehr Gewicht auf Token-Vermehrung und Schaden beim Eintritt. Die tatsächliche Siegquote wurde hier nicht ermittelt.

## Technische Prüfung

Jetmir umfasst 100 Karten inklusive Commander, 92 verschiedene Namen. Die drei Pathways wurden über die Vorderseite abgeglichen. Es gibt 25 gemeinsame Karten nach Kopienzahl, darunter Jetmir als Karte im Aragorn-Hauptdeck. 75 Kopien je Liste haben kein Gegenstück. Die zusätzlichen Standardländer sind enthalten. Die Jetmir-Liste enthält 36 Länder.

Die bestehende Engine ist auf Aragorn ausgerichtet. Ein vollständiger Jetmir-Adapter wurde nicht validiert. Der Basiskampf enthält Jetmir-Boni, belegt aber keine vollständige Umsetzung aller Jetmir-Karten, insbesondere von Token-Ersatz- und ETB-Effekten.

21 vorhandene Aragorn-Tests zu Draw Tracking, Mehrfarben-Triggern, Mana, Kampf, Pilot und Countern bestanden. Zwei zusätzliche lokale Basistests bestanden. Sie prüften sechs Kreaturenschwellen für Jetmir im vorhandenen sim.Game sowie GW- und RW-Cast-Trigger für Aragorn. Die Jetmir-Prüfung kontrolliert Schadensbonus, Doppelschlag und Tappen. Trampelschaden, vollständiger Pilot, Triggerreihenfolge und Interaktionen wurden dabei nicht geprüft. Die Tests sind keine vollständigen Viererpod-Simulationen.

## Spielpläne und gezielte Prüfung

| Merkmal | Aragorn V0 | Jetmir |
|---|---|---|
| Farben | Weiss, Blau, Rot, Grün | Weiss, Rot, Grün |
| Hauptmechanik | Farbige Zauber lösen einzeln Token, Scry, Schaden oder +4/+4 aus | Kreaturenzahl aktiviert kumulative Boni bei 3, 6 und 9 |
| Entwicklung | Mana fixen, Kreaturen und farbige Zauber sequenzieren | Viele Kreaturen und Token erzeugen, Jetmir rechtzeitig ausspielen |
| Finisher | Cast-Trigger, Combat, Overwhelming Stampede, Forth Eorlingas! | Jetmir, Akroma's Will, Token-Eintrittsschaden durch Purphoros und Warleader's Call |
| Resilienz | Einzelne wertvolle Engines und Schutz-/Counteroptionen | Breites Feld, Token-Ersatz durch Mondrak, Parallel Lives und Elspeth; empfindlich gegen Wipes |
| Kartenvorteil | Unter anderem Chulane, Beast Whisperer und The One Ring | Unter anderem Enduring Innocence, Tocasia's Welcome, Toski und Skullclamp |
| Interaktion | Blau ermöglicht Counter und Scry-Trigger zusätzlich zu Weiss | Weiss/Rot/Grün mit Schutz, Removal und situativen Antworten |

Die Rollen sind qualitative Einschätzungen der vorliegenden Listen. Ob eine Strategie häufiger gewinnt, bleibt offen.

Im Basiskampf wurden Jetmir mit 2, 3, 5, 6, 8 und 9 Kreaturen geprüft. Der Test bestand für Schadensbonus, Wachsamkeit als Nicht-Tappen und Doppelschlag. Bei Jetmir (5/4) und ausschliesslich 1/1-Token ergeben sich bei 3, 6 und 9 Kreaturen ohne Blocker 10, 22 und 80 Angriffsschaden, wenn alle angreifen können. Trampelschaden wurde nicht geprüft. Der Test erfasst keine Siegquote.

Der Basis-Cast-Test für Aragorn prüfte Weiss/Grün anhand Eladamri's Call und Weiss/Rot anhand Forth Eorlingas! Beide Tests bestanden. Die vollständige Triggerreihenfolge, legale Ziele unter Interaktion und der Jetmir-Pilot brauchen eigene Integrationstests.

## Empfohlene nächste Schritte

1. Jetmir als getrenntes Deckprojekt mit eigener Kommandeur- und Pilotkonfiguration anschliessen. Keine Aragorn-V0-Slots verändern.
2. Token-Ersatz, Eintrittsschaden, Jetmir-Schwellen, Trampelschaden, Schutz und Verhalten nach Wipes über den tatsächlichen Spielpfad prüfen.
3. Danach kurze gepaarte Diagnosepartien gegen dieselben B4-Profile durchführen. Erst bei validiertem Spielpfad Deck-Winrates vergleichen.
4. Historisch ausgeschlossene Karten nur bei einer konkreten Jetmir-Frage neu prüfen. Insbesondere sind Myrel, Hero of Bladehold, Skullclamp und Worldly Tutor aufgrund der anderen Synergien eigenständig zu beurteilen.

## Historisch ausgeschlossene Karten

Für alle zehn unten als OUT markierten Karten ist in den eingesehenen historischen cards.csv-Dateien mindestens ein natürlicher Zugriff dokumentiert. OUT bezeichnet eine frühere Aragorn-Entscheidung. Diese ist nach dem Reset keine Empfehlung für Jetmir. Die Zahl in der Tabelle dient nur als Nachweis, nicht als Leistungsmass.

## Vollständiger Kartenabgleich

| Karte | Aragorn | Jetmir | Historischer Aragorn-Status |
|---|---|---:|---|
| Adeline, Resplendent Cathar | Maindeck | 1 | — |
| Agate Instigator | — | 1 | — |
| Ainok Strike Leader | — | 1 | — |
| Akroma's Will | — | 1 | — |
| Anointed Procession | — | 1 | — |
| Aragorn and Arwen, Wed | Testboard | — | Testboard, keine aktive Karte |
| Aragorn, the Uniter | Commander | — | — |
| Arcane Denial | Maindeck | — | — |
| Arcane Signet | Maindeck | 1 | — |
| Archivist of Oghma | Maindeck | — | — |
| Arid Mesa | Maindeck | 1 | — |
| Artifact Mutation | — | 1 | — |
| Aura Mutation | — | 1 | — |
| Aura Shards | Maindeck | 1 | — |
| Aurelia, the Warleader | Testboard | — | Testboard, keine aktive Karte |
| Avacyn's Pilgrim | Maindeck | — | — |
| Battlefield Forge | — | 1 | — |
| Beast Whisperer | Maindeck | — | — |
| Beregond of the Guard | Maindeck | — | — |
| Birds of Paradise | Maindeck | 1 | — |
| Bloodstained Mire | Maindeck | — | — |
| Bloom Tender | Maindeck | — | — |
| Boromir, Warden of the Tower | Maindeck | 1 | — |
| Boros Charm | — | 1 | OUT · Drawn N=572, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-interaction-slots-01/report/cards.csv) · User cutoff below Aurelia Draw WR |
| Boseiju, Who Endures | Maindeck | — | — |
| Bountiful Promenade | Maindeck | 1 | — |
| Branchloft Pathway | — | 1 | — |
| Breeding Pool | Maindeck | — | — |
| Brushland | — | 1 | — |
| Call the Coppercoats | — | 1 | — |
| Captain Sisay | Maindeck | — | — |
| Champion of Lambholt | — | 1 | — |
| Charismatic Conqueror | — | 1 | — |
| Chord of Calling | Testboard | — | Testboard, keine aktive Karte |
| Chulane, Teller of Tales | Maindeck | — | — |
| City of Brass | Maindeck | — | — |
| City on Fire | — | 1 | — |
| Clifftop Retreat | — | 1 | — |
| Command Tower | Maindeck | 1 | — |
| Containment Priest | Maindeck | — | — |
| Cragcrown Pathway | — | 1 | — |
| Cultivate | — | 1 | — |
| Dawn's Truce | — | 1 | — |
| Deflecting Swat | — | 1 | — |
| Delighted Halfling | Maindeck | — | — |
| Dennick, Pious Apprentice | Maindeck | — | — |
| Drannith Magistrate | Maindeck | — | — |
| Eladamri's Call | Maindeck | 1 | — |
| Eldritch Evolution | Testboard | — | Testboard, keine aktive Karte |
| Elspeth, Storm Slayer | — | 1 | — |
| Elspeth, Sun's Champion | — | 1 | — |
| Elvish Mystic | Maindeck | — | — |
| Elvish Spirit Guide | Testboard | — | Testboard, keine aktive Karte |
| Enduring Innocence | — | 1 | — |
| Enduring Vitality | Maindeck | — | — |
| Enlightened Tutor | — | 1 | OUT · Drawn N=398, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User removed Game Changer candidate |
| Erode | Maindeck | — | — |
| Esper Sentinel | Maindeck | 1 | — |
| Exotic Orchard | Maindeck | — | — |
| Faramir, Steward of Gondor | Testboard | — | Testboard, keine aktive Karte |
| Fierce Guardianship | Maindeck | — | — |
| Finale of Devastation | Testboard | — | Testboard, keine aktive Karte |
| Flare of Fortitude | Maindeck | — | — |
| Flawless Maneuver | Maindeck | 1 | — |
| Flooded Strand | Maindeck | — | — |
| Forest | Maindeck | 4 | — |
| Forth Eorlingas! | Maindeck | — | — |
| Fyndhorn Elves | Maindeck | — | — |
| Gaea's Cradle | Maindeck | — | — |
| Galadriel, Light of Valinor | Maindeck | — | — |
| Gemstone Caverns | Maindeck | — | — |
| Goldnight Commander | — | 1 | — |
| Grand Abolisher | Maindeck | — | — |
| Grand Crescendo | — | 1 | — |
| Green Sun's Zenith | Maindeck | — | — |
| Greymond, Avacyn's Stalwart | Maindeck | — | — |
| Hallowed Fountain | Maindeck | — | — |
| Hanweir Garrison | — | 1 | — |
| Henneth Annûn | Maindeck | — | — |
| Hero of Bladehold | — | 1 | OUT · Drawn N=326, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User requested cut after B4 review |
| Heroic Intervention | — | 1 | OUT · Drawn N=710, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User cutoff below Aurelia Draw WR |
| Heronblade Elite | Maindeck | — | — |
| Horn of Gondor | Maindeck | — | — |
| Hushwood Verge | Maindeck | — | — |
| Illustrious Wanderglyph | — | 1 | — |
| Impact Tremors | — | 1 | — |
| Imperial Recruiter | Testboard | — | Testboard, keine aktive Karte |
| Inga and Esika | Maindeck | — | — |
| Intruder Alarm | Maindeck | — | — |
| Island | Maindeck | — | — |
| Jetmir's Garden | — | 1 | — |
| Jetmir, Nexus of Revels | Maindeck | 1 | — |
| Jungle Shrine | — | 1 | — |
| Karlach, Fury of Avernus | — | 1 | — |
| Karplusan Forest | — | 1 | — |
| Kinnan, Bonder Prodigy | Maindeck | — | — |
| Krenko, Tin Street Kingpin | — | 1 | — |
| Kutzil, Malamet Exemplar | Maindeck | — | — |
| Kyler, Sigardian Emissary | Maindeck | — | — |
| Lavinia, Azorius Renegade | Maindeck | — | — |
| Lightning Greaves | — | 1 | OUT · Drawn N=578, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-interaction-slots-01/report/cards.csv) · User cutoff below Aurelia Draw WR |
| Llanowar Elves | Maindeck | — | — |
| Loran of the Third Path | Testboard | — | Testboard, keine aktive Karte |
| Mana Confluence | Maindeck | — | — |
| March of the Multitudes | — | 1 | — |
| Marsh Flats | Maindeck | — | — |
| Mass Appeal | Maindeck | — | — |
| Mentor of the Meek | Maindeck | — | — |
| Misty Rainforest | Maindeck | — | — |
| Mondrak, Glory Dominus | — | 1 | — |
| Mother of Runes | Maindeck | — | — |
| Mountain | Maindeck | 3 | — |
| Myrel, Shield of Argive | — | 1 | OUT · Drawn N=632, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-remaining-categories-01/report/cards.csv) · User cutoff below Aurelia Draw WR |
| Nature's Will | Testboard | — | Testboard, keine aktive Karte |
| Needleverge Pathway | — | 1 | — |
| Noble Hierarch | Maindeck | — | — |
| Otawara, Soaring City | Maindeck | — | — |
| Overgrown Farmland | — | 1 | — |
| Overwhelming Stampede | Maindeck | — | — |
| Paladin Danse, Steel Maverick | Maindeck | — | — |
| Parallel Lives | — | 1 | — |
| Path to Exile | Maindeck | 1 | — |
| Paths of the Dead | Maindeck | — | — |
| Plains | Maindeck | 4 | — |
| Plaza of Heroes | Maindeck | — | — |
| Prava of the Steel Legion | — | 1 | — |
| Professional Face-Breaker | Maindeck | — | — |
| Purphoros, God of the Forge | — | 1 | — |
| Queen Allenal of Ruadach | — | 1 | — |
| Rabble Rousing | — | 1 | — |
| Ragavan, Nimble Pilferer | Testboard | — | Testboard, keine aktive Karte |
| Ranger-Captain of Eos | Maindeck | — | — |
| Reconnaissance | Testboard | — | Testboard, keine aktive Karte |
| Recruiter of the Guard | Maindeck | — | — |
| Reflecting Pool | — | 1 | — |
| Rejuvenating Springs | Maindeck | — | — |
| Rhys the Redeemed | — | 1 | — |
| Roaming Throne | Maindeck | — | — |
| Rockfall Vale | — | 1 | — |
| Rootbound Crag | — | 1 | — |
| Sacred Foundry | Maindeck | 1 | — |
| Samut, Hazoret's Champion | Maindeck | — | — |
| Scalding Tarn | Maindeck | — | — |
| Scute Swarm | — | 1 | — |
| Sea of Clouds | Maindeck | — | — |
| Second Harvest | — | 1 | — |
| Secure the Wastes | — | 1 | — |
| Selvala, Heart of the Wilds | Maindeck | — | — |
| Sink into Stupor | Maindeck | — | — |
| Skullclamp | — | 1 | OUT · Drawn N=562, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User cutoff below Aurelia Draw WR |
| Sol Ring | Maindeck | 1 | — |
| Song of Totentanz | — | 1 | — |
| Spectator Seating | Maindeck | 1 | — |
| Spellseeker | Testboard | — | Testboard, keine aktive Karte |
| Spire Garden | — | 1 | — |
| Stomping Ground | Maindeck | 1 | — |
| Sundown Pass | — | 1 | — |
| Sunpetal Grove | — | 1 | — |
| Swan Song | Maindeck | — | — |
| Swiftfoot Boots | — | 1 | — |
| Swords to Plowshares | Maindeck | 1 | — |
| Teferi's Protection | — | 1 | OUT · Drawn N=309, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User removed Game Changer candidate |
| Temple Garden | Maindeck | 1 | — |
| Tendershoot Dryad | — | 1 | — |
| Thalia, Guardian of Thraben | Maindeck | — | — |
| Thalia, Heretic Cathar | Testboard | — | Testboard, keine aktive Karte |
| The One Ring | Maindeck | — | — |
| The Queen of Dale | Maindeck | — | — |
| Tocasia's Welcome | — | 1 | — |
| Torens, Fist of the Angels | Maindeck | — | — |
| Toski, Bearer of Secrets | — | 1 | OUT · Drawn N=433, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User requested cut after B4 review |
| Voice of Victory | Maindeck | — | — |
| Warleader's Call | — | 1 | — |
| Welcoming Vampire | Maindeck | 1 | — |
| Will of the Mardu | — | 1 | — |
| Windswept Heath | Maindeck | 1 | — |
| Witch Enchanter | Maindeck | — | — |
| Wolverine Riders | — | 1 | — |
| Wooded Foothills | Maindeck | 1 | — |
| Worldly Tutor | — | 1 | OUT · Drawn N=384, [Quelle](https://github.com/schmidmerlin/MTG-Decktester/blob/main/archive/aragorn/results/2026-12-27-b4-expanded-exploratory/cards.csv) · User requested cut after B4 review |
| Yavimaya, Cradle of Growth | Maindeck | — | — |
| Éowyn, Shieldmaiden | Testboard | — | Testboard, keine aktive Karte |

## Quellen und Grenzen

Projektliste und historische Ergebnisdateien im Repository. Die Auswertung prüfte vorhandene N>0 in ausgewählten archivierten Berichten. Fehlende OUT-Markierung beweist keine fehlende historische Prüfung. Frühere Daten sind durch den Reset für Optimierung ausgeschlossen.
[Jetmir – offizielle Release Notes](https://magic.wizards.com/en/news/feature/streets-new-capenna-release-notes)
[Aragorn – offizielle Release Notes](https://magic.wizards.com/en/news/feature/the-lord-of-the-rings-tales-of-middle-earth-release-notes)
[Elspeth und Token-Ersatzeffekte](https://magic.wizards.com/en/news/feature/tarkir-dragonstorm-release-notes)
