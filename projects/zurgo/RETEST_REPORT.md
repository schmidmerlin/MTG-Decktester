# Zurgo · N300 retest

The submitted deck, Python pilot and B3/B4 opponent profiles were unchanged.
The retest used 300 attempts per bracket, paired seeds 13000–13299 and
rotating seats. The first sample used 12000–12299. Results remain separate.

| Bracket | Wins | Losses | Limits | Timeouts | Completed WR | 95% Wilson interval | First WR | Mean winning turn |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| B3 | 127 | 169 | 4 | 0 | 42.9% | 37.4–48.6% | 46.4% | 9.50 |
| B4 | 53 | 247 | 0 | 0 | 17.7% | 13.8–22.4% | 15.8% | 9.64 |

The eight-second watchdog and 30-round limit remain in place. Limits and
timeouts are excluded from win-rate denominators. These samples overlap in
neither seed nor games. Differences do not establish a change in deck strength.

## Windcrag Siege

In completed games, the recorded cast attempts selected Mardu 44 times in B3
and 32 times in B4. Jeskai was selected zero times. The normal pilot leaves
the mode unspecified and the casting path defaults to Mardu. These are cast
attempts, not confirmed resolutions.

| Bracket | Access WR / N | Played WR / N | T4 WR / N |
| --- | --- | --- | --- |
| B3 | 56.4% / 55 | 61.4% / 44 | 51.9% / 27 |
| B4 | 26.7% / 45 | 28.1% / 32 | 12.0% / 25 |

Windcrag looks stronger in this sample than in the first. Conditional results
are sensitive to game state and sample size. The pilot still has the previously
documented trigger-order, Caesar, Skullclamp and Firebender limitations.
This retest cannot establish the effect of correcting them.

## Results

[Raw results](n300-retest/results.json) and the full sortable reports for
[B3](results/n300-retest-b3/report.html) and
[B4](results/n300-retest-b4/report.html) retain all 96 cards.
Drawn includes recorded access and tutors. Played is per game, and fetch
targets can be recorded instead of the fetch itself. T4 is access by turn 4.
The commander is not drawn. No separate tutor statistics were recorded.

Reproduce with `python3 projects/zurgo/run_n300_retest.py /tmp/zurgo-retest.json`.
The report builder reads the checked-in results. Copy a new run to the retest
input only when intentionally replacing this sample.
