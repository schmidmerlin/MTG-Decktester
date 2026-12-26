# Aragorn · B3/B4 contrast investigation

## Evidence

The same list was tested for 300 games per bracket. Aragorn won 193/300 (64.3%) in B3 and 123/300 (41.0%) in B4. The current report uses the absolute difference between the separately standardized effects. These are associations with access or play, not causal card effects.

The table below gives selected observations. Standardized values are relative to the deck WR of each bracket, with separate SDs. N is the number of games in the metric. Examples are exploratory selections from 100 cards.

| Card and metric | B3 WR (N) | B4 WR (N) | B3 std | B4 std |
|---|---:|---:|---:|---:|
| Paladin Danse · T4 | 83.3% (24) | 29.2% (24) | +2.72 | −1.50 |
| Adeline · T4 | 74.1% (27) | 29.6% (27) | +1.39 | −1.44 |
| Arcane Denial · T4 | 46.2% (26) | 50.0% (24) | −2.60 | +1.14 |
| Lavinia · T4 | 48.0% (25) | 42.3% (26) | −2.33 | +0.17 |
| Eladamri's Call · Drawn | 76.2% (80) | 70.3% (64) | +2.52 | +4.73 |
| Command Tower · Drawn | 84.5% (84) | 53.2% (79) | +4.28 | +1.96 |
| Path to Exile · Drawn | 77.9% (95) | 60.0% (80) | +2.87 | +3.07 |

There are 99 eligible Drawn contrasts, 98 Played and 99 T4. One Drawn, six Played and 45 T4 contrasts reverse sign relative to their bracket baseline. These counts are descriptive and not independent tests. The SDs for Drawn are 4.72 pp in B3 and 6.19 pp in B4. A higher standardized value can coexist with a lower raw WR or a similar raw deviation.

## Possible explanations

1. Early board development may be less reliable in B4. Adeline and Paladin Danse show large T4 reversals, but Adeline's overall Drawn effects are almost identical (+2.73, +2.76). This is a timing hypothesis, not a finding that Adeline is weak in B4. Check early removal, wipe exposure, board retention and meaningful attacks.
2. Interaction may have different timing and targets. Arcane Denial and Lavinia have more favourable early relative results in B4. Check which spells or combo lines were actually present, payable and stopped. Arcane Denial's Played effects are similar (+1.45, +1.59); the T4 observation cannot establish that its use caused the difference.
3. Creature access may matter more under B4 conditions. Eladamri's Call has a higher relative Drawn and Played effect in B4. Compare tutor targets, mana and timing, and whether it finds a needed answer or engine. This report does not distinguish those routes.
4. Some effects are stable or move in the opposite direction. Path to Exile has similar Drawn effects. Command Tower is stronger relative to the B3 baseline. Check opening mana and color availability before attributing a land contrast to opponent strength.

## What differs in the models

B3 samples aggro, stompy, control_combo and voltron with calibrated shares. B4 samples board, ramp, artifacts, graveyard, spells and control with different weights. Combo readiness and start windows, answer selection and resource rules also differ. The B4 adapter models named answers and certain spell windows; B3 uses a different profile and response abstraction. The difference therefore combines archetype mix and model behaviour.

No per-opponent or event-conditioned breakdown is present in the contrast summary. The results cannot establish which opponent behaviour produced the observed differences. T4 groups contain only about 20–40 observations for many cards, and multiple comparisons amplify apparent extremes. Played is also selected by pilot decisions and game state.

## Next check

First use any retained game logs to compare opponent types, early threats, answers available and used, combo attempts stopped, board loss and turns survived. If these events were not retained, run a small targeted scenario audit only after agreeing the plan. Hold the deck and pilot fixed, then vary one opponent mechanism at a time. Prioritize early board pressure and combo/stack interaction. Record opportunities and successes. Keep scenarios separate from the reference runs and do not change cards based on this screen.
