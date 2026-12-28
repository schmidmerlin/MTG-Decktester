# Aragorn · B3/B4 fresh comparison · 500 games each

| Bracket | Wins | Losses | Win rate | 95% Wilson interval |
|---|---:|---:|---:|---:|
| B3 | 328 | 172 | 65.6% | 61.3–69.6% |
| B4 | 197 | 303 | 39.4% | 35.2–43.7% |

No draws, limits or technical errors in the final runs. The paired difference is 26.2 percentage points (approximate paired 95% interval 20.5–31.9). The same 500 seeds and balanced seats were used in each bracket. The current 99-card main deck and commander were unchanged. Testboard cards were excluded. Bracket profiles and their established selection weights were retained. Pilot elimination counts as a loss.

## Reports

[Sortable card comparison](report.html) · [Full CSV](cards.csv) · [JSON](summary.json) · [Event counts](events.json)

All 100 cards are included. 97 have a rank sum and 81 meet both 100 Drawn and 40 T4 in both brackets. The commander is not naturally drawn. Card effects are standardized within each bracket and metric. The current contrast is |B3 std − B4 std|. Effects are descriptive associations and do not establish causal card strength.

## Investigation

The prior hypothesis of more targeted removal against the B4 pilot is not supported by total recorded losses. B3 has 669 and B4 271 pilot losses to targeted removal. Of recorded opponent targeted losses to other seats, 377 and 98 respectively were on non-pilot opponents. The pilot share is 64.0% in B3 and 73.4% in B4. These counts describe resolved logged losses, not attempted spells. Mean final rounds were 9.17 and 7.40, so exposure differs. Through turn 4, pilot targeted losses were 157 and 113. Recorded opponent wipes were 178 and 53. B3 still has more wipes in the model.

Esper Sentinel has Drawn standardized effects +2.90 / +3.72 (B3/B4) and Played +1.83 / +1.86. This batch does not establish a B3 advantage. Command Tower Drawn is +2.55 / +2.33. City of Brass is +1.64 / +1.31, Mana Confluence +0.59 / +1.72, and Sea of Clouds +1.25 / +1.93. The lands do not share one bracket pattern. Intruder Alarm leads the combined contrast ranking, with Drawn +0.36 / +3.51 and T4 −1.64 / +2.01. Treat this as a lead for inspection, not a swap recommendation.

The original attempt had one B3 technical error caused by Flare's sacrifice payment using Cradle mana calculated before the sacrifice. Payment is now recalculated with each sacrifice candidate absent. Both full samples were rerun after the fix. The failed attempt is excluded. Earlier model versions cannot be pooled with this run.

## Reproduction

At the repository root, with Python 3 and a new output directory:

```sh
export PYTHONHASHSEED=0
python projects/aragorn/tests/run_contrast_500.py --out /tmp/aragorn-500
python projects/aragorn/tests/audit_contrast_500.py --reference /tmp/aragorn-500 --out /tmp/aragorn-events.json
python tools/bracket_contrast.py --b3 /tmp/aragorn-500/B3.jsonl --b4 /tmp/aragorn-500/B4.jsonl --b3-adapter projects/aragorn/tests/run_b3.py --out /tmp/aragorn-report
```

The event audit replays the same games and verifies every game record. Raw game files are not committed.
