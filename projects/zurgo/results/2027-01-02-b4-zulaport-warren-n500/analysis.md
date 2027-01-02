# Zurgo B4 · Zulaport vs Warren N500

Matched seeds and seats, one slot changed. The baseline uses Warren Soultrader.
The test uses Zulaport Cutthroat. The confirmed main deck remains unchanged.

| Arm | Wins | WR | Wilson 95% |
|---|---:|---:|---|
| Warren | 138/500 | 27.6% | 23.9–31.7% |
| Zulaport | 142/500 | 28.4% | 24.6–32.5% |

Difference Zulaport minus Warren: +0.80 percentage points.
Paired bootstrap 95% interval -0.20 to +2.00 pp.
Same seeds can diverge after different actions. Only pairs valid in both arms
enter the paired comparison. Attempts and excluded limits are in paired_summary.json.

| Card | Metric | Wins / games | WR |
|---|---|---:|---:|
| Warren Soultrader | drawn | 27/80 | 33.8% |
| Warren Soultrader | played | 26/67 | 38.8% |
| Warren Soultrader | t4 | 20/58 | 34.5% |
| Zulaport Cutthroat | drawn | 31/80 | 38.8% |
| Zulaport Cutthroat | played | 31/72 | 43.1% |
| Zulaport Cutthroat | t4 | 23/58 | 39.7% |

Card-conditioned rates are descriptive and can be noisy. Drawn and T4 include
successful fetches. Tutor draws are separate. Played includes tutor-to-board.
The full test-arm card table is in cards.csv. Raw games and the baseline are
stored under the project results directory.
