# Aragorn v0.6 test

The supplied 99-card library plus Aragorn was tested against weighted random B4 opponents. There were no deck substitutions. Each of four pilot seats received 75 games. The final sample contains 300 wins/losses and no draws, limits or technical errors. No win-rate weighting was used.

| Result | Value |
|---|---:|
| Wins | 115 |
| Losses | 185 |
| Win rate | 38.3% |
| Approximate 95% Wilson interval | 33.0–43.9% |
| Mean ending round | 7.69 |
| Mean winning round | 8.06 |
| Losses to opposing combos | 142 |
| Life-total elimination | 39 |
| Commander-damage elimination | 4 |

Actual opponent appearances out of 900 slots were Board 267, Ramp 188, Artifacts 134, Graveyard 131, Spells 92 and Control 88. These are random draws with the established 30/20/15/15/10/10 probabilities, not fixed quotas. Duplicate archetypes are permitted.

## New behaviour

The Aurelia Board prototype replaces Board's abstract combo route. Aurelia triggered 261 times in 111 games. Assault supplied twelve additional combats in seven games. Akroma's Will resolved in five games. Sword connected 43 times in the recorded combat summaries. Engine removal/bounce was recorded fourteen times across eleven games. Board dealt 2,437 damage to Aragorn across the entire sample.

Galadriel selected mana 71 times, draw 66 times and counters 54 times. Selvala activated 156 times and caused nineteen opponent draws across fourteen games. These are implementation diagnostics; they do not establish the cards' marginal value.

Pressure was flagged at least once in 44 games; Aragorn won thirteen (29.5%, approximate interval 18.2–44.2%). That condition is endogenous: a deck's earlier decisions influence whether it reaches a pressured state. Card-specific pressure-draw samples are mostly too small for reliable ranking. Immediate and board-deficit reasons are retained separately in the raw events and CSV.

The flag uses public information after untap and before the start-turn draw. Its combat estimate is deliberately simple and does not foresee hidden spells or all extra-combat sequences. Public combo setup is a separate recorded reason. Natural draws under the flag are separate from tutors.

## Interpretation

Combat pressure is represented more concretely, but the prototype still needs calibration. A lower Aragorn win rate is not sufficient evidence of a better model. The three named support cards occupy exact hidden positions without tutors or redundant substitutes, so this version may understate their access in a tuned Aurelia deck.

Do not infer improvement or deterioration of the new Aragorn deck from earlier percentages: deck, opponent model and table distribution changed together. No swaps, marginal-effects experiment or power-level assignment was performed.

The generic core, B3/B4 profiles and card/deck instructions remain separately stored. Kastral V28/V29's flying/reach and permanent-type updates were reviewed and adapted. Later chat-only rebound/protection corrections could not be source-verified; they are catalogued as pending and their cards are absent from this deck. B3 received regression checks, not a new full deck test.

## Deliverables and reproducibility

Aragorn_v06_All_Cards.csv contains all 100 cards, including commander and lands, natural-draw/played/T4 rates and counts, conditional pressure rates, tutor exposure and ranking. The static HTML inside the package has a combined table followed by category tables. Rankings are descriptive; eligibility is at least twenty observations per condition. No loss weighting.

The package includes final raw events, the weighted schedule in each record, source and test runners. Thirty-five shared tests and four card tests passed. Seven complete raw traces were reproduced after moving pilot preferences to a separate policy file. Invalid development outputs are excluded from the package and this result.
