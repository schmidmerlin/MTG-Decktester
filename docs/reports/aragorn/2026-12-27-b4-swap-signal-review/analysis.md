# B4 Swap Signal Review

## Scope and effect

The full-pool qualification classified 82 swapboard cards as 30 Strong,
25 Uncertain and 27 Weak. The subsequent Drawn cutoff reduced the active
pool from 55 to 45, leaving 29 Strong, 16 Uncertain and 37 Weak overall.
It also changed 12 mainboard tags. That exceeded the intended swapboard
scope. This snapshot restores the previous mainboard tags (77 Strong,
22 Uncertain, 0 Weak) without changing the deck.

All 29 current Strong swapboard cards were reviewed. Two move to Uncertain.
The swapboard now has 27 Strong, 18 Uncertain and 37 Weak, with 45 active
candidates. Four cards retain Strong pending confirmation. No games were played.

## Decisions

Beast Within moves to Uncertain. Drawn 35.0% (100), Played 22.5% (40),
T4 21.6% (51). Broad green removal is useful, but the conflicting Played
result and opposing 3/3 make the slot less clear.

Get Lost moves to Uncertain. Drawn 33.3% (102), Played 28.2% (71),
T4 22.7% (66). The two Maps and lower Played rate leave competition from
other removal open.

The other 23 retain Strong on the available high relative signals. The
restricted cohort is used where available, otherwise the full cohort is
labelled separately. A high signal in one adequately sampled metric can
justify retention even if the card is situational.

## Confirmation requested

| Card | Evidence | Decision to confirm |
|---|---|---|
| Teferi's Protection | Restricted 33.0% Drawn (100), 40.7% Played (27), 19.6% T4 (51) | Keep Strong for broad protection or move to Uncertain given the small Played sample? |
| Chrome Mox | Restricted 33.3% Drawn (102), 32.7% Played (98), 22.7% T4 (66) | Keep Strong for free mana or move to Uncertain given mixed results? |
| Cyclonic Rift | Full 30.0% Drawn (100), 30.2% Played (106), 13.2% T4 (53) | Keep Strong for flexible overload or move to Uncertain? No restricted retest. |
| Rhystic Study | Restricted 35.6% Drawn (101), 38.0% Played (79), 17.6% T4 (51) | Keep Strong for repeatable draw or move to Uncertain given the lower T4 result? |

All four remain Strong until the user confirms a change. In particular,
late-game cards need not have high T4 results.

## Method and limits

The upper quartile of each metric among swapboard cards with Drawn N≥100,
Played N≥40 or T4 N≥40 is used as a descriptive high-signal screen.
Restricted thresholds are 36.39%, 38.99%, 24.01%. Full-cohort thresholds
are 30.07%, 33.33%, 19.34%. Each metric has its own eligible set.
These thresholds are exploratory and do not establish statistical significance.
Cohorts are not combined. Repeated draws and played games overlap, and
multiple swaps complicate attribution. Missing measurements remain blank.

The proposed command is documented in https://github.com/schmidmerlin/MTG-Decktester/blob/main/docs/SWAP_SIGNAL_REVIEW.md.
