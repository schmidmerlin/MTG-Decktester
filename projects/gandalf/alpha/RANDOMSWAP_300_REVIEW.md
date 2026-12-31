# Alpha random swaps · B3 and B4

Frozen Alpha, two nonland replacements and one land replacement per game.
All 24 unprotected nonlands and all 39 land options were eligible cuts.
The 25 nonland and 11 land candidates were balanced by valid natural/fetch
Drawn coverage, never by outcomes. No fixed pairs. Each incoming card reached
at least 300 Drawn observations in each bracket.

| Bracket | Games | Wins | Losses | Limits | Valid WR |
|---|---:|---:|---:|---:|---:|
| B3 | 12,400 | 5,558 | 6,789 | 53 | 45.02% |
| B4 | 17,600 | 2,226 | 15,280 | 94 | 12.72% |

Drawn includes retained opening hands, natural draws and fetched lands.
Played includes casts and lands put onto the battlefield by fetches. T4
includes Drawn through the end of the pilot's fourth turn. Limits are excluded
from rates. Tutor access is not separately collected. Results include all
eligible games, not just baseline games. Each bracket reports all 136 cards.

## Exploratory findings

B3 nonland Drawn leaders among incoming cards were Inspired Ultimatum
(60.4%, N=303), Cyclonic Rift (59.3%, N=300), and Intuition (59.1%, N=301).
B4 leaders were Approach of the Second Sun (31.4%, N=306), Mnemonic Deluge
(30.7%, N=306), and Unexpected Windfall (30.7%, N=300).
Seachrome Coast led incoming lands in both brackets (B3 61.0%, N=372;
B4 29.3%, N=369). These are conditional associations, not measured isolated
card improvements. Two other replacements can affect each observation.
The Alpha fixed baselines were B3 46.03% and B4 11.71%. Different seeds and
mixed decks make differences descriptive only.

## Verification and limitations

Pool preflight and seven new focused tests passed. Existing tests were included
in the pool gate. The exported CSV counts were independently reconciled to
the compressed game records. Raw game records are retained in the local run
directory; the published reports contain aggregated data and run manifests.
Opponent library searches are abstracted, including basic-land grants from
Winds of Abandon. The pilot remains heuristic. Validate promising candidates
with controlled single-card swaps before changing Alpha.
