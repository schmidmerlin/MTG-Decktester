# Focused Aragorn swap review

## Decision

Jeska's Will for Aura Shards is accepted by the user. Land count remains a separate decision. The main deck has not been changed in this preliminary review. Implement the accepted swap when updating the deck and reconcile the candidate manifest and pilot metadata first.

## Evidence

The B4 focused table contains all 56 combinations of the eight named incoming cards and seven named outgoing cards. Baseline 61/300 wins. Rates are paired by seed, with technical limits excluded. These are exploratory point estimates selected from 957 comparisons.

The B3 environment disconnected during execution. Its partial results were not published, and B3 swap rankings and cross-bracket conclusions cannot be verified. No additional simulations were started for this review.

## Existing telemetry

The separate 20,280-attempt B4 retained-pool exploration used four simultaneous category-matched swaps. Aragorn and Arwen had 1,038 natural first accesses and no tutor-first access in the inspected records. It was played 440 times, with 263 wins and mean play turn 7.67. These observations do not establish why the card won. Life gained, removal events and board state at triggers were not recorded.

Bloom Tender was played in 3,891 games. In 2,067 of these an earlier-turn nonland permanent with a nongreen color had been played. Another 1,347 had such a permanent played on the same turn. These counts can overlap. Earlier play does not prove the permanent remained on the battlefield or that Bloom produced extra mana.

Bloom and Intruder Alarm were both played in 743 games where both cards were in the list, with 450 wins. Bloom alone was played in 2,925 games, with 736 wins. Alarm alone was played in 2,105 games, with 586 wins. Neither was played in 12,096 games, with 1,891 wins. These are associations across different decks, with strong selection by game length and board state. They cannot establish a combo effect.

Lavinia's body and abilities cannot be separated with these logs. The pilot models free-spell blocking and some named opponent spell restrictions. No per-ability attribution is available.

## Proposed workstep

Name: Board Context Review. Command: Board Context Review Request.

Use the unchanged deck in each bracket to establish baseline deck WR and card-level Drawn, Played and T4 rates with adequate early coverage. Report the actual sample and stop at an agreed budget. Sideboard cards have no unchanged-deck card baseline until included in a variant.

For future instrumentation record permanent instance IDs, controller, turn and phase, board snapshot immediately before and after each cast/entry/attack, mana produced and spent, triggered ability source and result, life changes, removal cause, and commander presence and triggers. Record failed opportunities and turn order. Include opponents and the full game outcome.

Explore pair and package associations conditional on turn, mana, game length, bracket, deck membership and commander presence. Compare both-played, one-played and neither-played groups with counts and uncertainty. Account for multiple comparisons and selection. Observational co-play does not isolate individual effects. Matched interventions or ability ablations would require a separately approved experiment. No new tests are authorized by this proposal.
