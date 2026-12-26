# Aragorn · B3/B4 colour-aware comparison

| Bracket | Wins | Losses | Draws | Technical limits | Win rate | 95% Wilson interval |
|---|---:|---:|---:|---:|---:|---|
| B3 | 288 | 205 | 0 | 7 | 58.4% | 54.0–62.7% |
| B4 | 113 | 387 | 0 | 0 | 22.6% | 19.2–26.5% |

500 attempts per bracket, seeds and seat schedule reused from the previous 500-game comparison. Aragorn and the 99-card main deck unchanged. The testboard is excluded. Opponent selection weights unchanged. The new colour-aware response pools change the engine cohort. Do not pool with earlier results.

The seven B3 games exceeded the technical guard of 200 pilot permanents before combat. They are excluded from valid-game win rates. No wins are imputed. If all seven were losses or wins, the B3 rate across attempts would be 57.6–59.0%. The guard is documented in the runner. The paired difference on 493 valid pairs is 35.7 percentage points, approximate 95% interval 30.1–41.3.

## Observed interaction

Counts cover completed games only. Opponent casts count spent response cards, including answers stopped by protection or counters. Resolved wipes count wipe events. Targeted losses count removed permanents, not attempted casts.

| Per valid game | B3 | B4 |
|---|---:|---:|
| Removal casts | 2.26 | 2.45 |
| Wipe casts | 0.64 | 0.53 |
| Counter casts | 0.11 | 0.67 |
| Resolved wipes | 0.56 | 0.44 |
| Targeted pilot losses | 0.88 | 1.35 |
| Targeted other-seat losses | 0.80 | 0.61 |

B4 now has more recorded targeted losses against Aragorn and more counters. B3 still resolves more wipes per valid game. Game lengths and board exposure differ, so these counts are descriptive. B4's lower win rate cannot be attributed to one change alone.

## Card observations

Esper Sentinel Drawn: 68.4% (N=114) in B3 and 37.1% (N=97) in B4. Relative to each bracket's base, its standardized Drawn effect is +2.19 and +3.19. Command Tower is +2.65 and +3.71. City of Brass, Mana Confluence and Sea of Clouds differ in their relative effects. The results do not establish causal card strengths. The high contrast for Containment Priest and Overwhelming Stampede merits inspection before any decision.

[Sortable report](report.html) · [CSV](cards.csv) · [JSON](summary.json) · [Event counts](events.json)

## Reproduction

From the repository root, with fresh output directories:

```sh
PYTHONHASHSEED=0 python projects/aragorn/tests/run_profile_contrast.py --out /tmp/aragorn-profile
python tools/bracket_contrast.py --b3 /tmp/aragorn-profile/B3.jsonl --b4 /tmp/aragorn-profile/B4.jsonl --b3-adapter projects/aragorn/tests/run_b3.py --out /tmp/aragorn-profile-report
```

The runner exits nonzero when technical limits occur. Raw files remain available for analysis. The HTML contains all 100 cards. Earlier results and the deck were left unchanged.
