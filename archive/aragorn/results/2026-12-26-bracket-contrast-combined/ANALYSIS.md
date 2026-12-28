# Aragorn B3/B4 · Sample Extension investigation

## Result

The additional 300 games per bracket reproduced the broad deck win rates. They did not reproduce all of the original card contrasts.

| Bracket | Original | Fresh extension | Combined |
|---|---:|---:|---:|
| B3 | 193/300 (64.3%) | 187/300 (62.3%) | 380/600 (63.3%) |
| B4 | 123/300 (41.0%) | 123/300 (41.0%) | 246/600 (41.0%) |

No draws, limits or technical errors in these batches. Both use the unchanged deck, pilot, opponent profiles and matched seed schedule. The original simulation fingerprints were verified. An isolated copy restored the historical reporting-only run_report.py because the original fingerprint includes that file.

## Card comparisons

Values below are standardized effects, shown B3 / B4. Each batch has its own SDs. The combined report recalculates the scales and ranks on all 600 games per bracket.

| Card | Metric | Original | Fresh | Combined |
|---|---|---:|---:|---:|
| Command Tower | Drawn | +4.28 / +1.96 | +2.25 / +0.83 | +4.27 / +1.90 |
| City of Brass | Drawn | +1.50 / +3.74 | +0.91 / +1.42 | +1.56 / +3.38 |
| Sea of Clouds | Drawn | +2.34 / +4.43 | +1.36 / +1.20 | +2.39 / +3.45 |
| Gaea's Cradle | Drawn | +2.97 / +2.85 | +1.55 / +1.54 | +2.92 / +2.83 |
| Esper Sentinel | Drawn | +3.02 / +1.20 | +1.52 / +2.33 | +2.97 / +2.32 |
| Esper Sentinel | Played | +1.77 / +1.35 | +1.41 / +1.76 | +1.85 / +1.80 |
| Adeline | T4 | +1.39 / −1.44 | +1.16 / +0.23 | +1.65 / −0.75 |
| Paladin Danse | T4 | +2.72 / −1.50 | +0.37 / +0.47 | +1.72 / −0.53 |
| Arcane Denial | T4 | −2.60 / +1.14 | +0.61 / +0.18 | −0.84 / +0.74 |
| Lavinia | Drawn | +0.92 / +2.94 | +1.58 / +2.19 | +1.74 / +3.32 |
| Eladamri's Call | Drawn | +2.52 / +4.73 | +2.19 / +2.78 | +3.14 / +4.89 |

Command Tower's B3-leaning Drawn effect persists, but City of Brass and Sea of Clouds lean B4 and Cradle is similar. Reliable mana does not move uniformly. Check land timing, colours and mulligans before interpreting a land association as an opponent effect.

Esper Sentinel's apparent B3 advantage weakens. Its fresh Drawn contrast reverses and its combined Played effects are almost equal. The raw Drawn effect difference is +0.5 pp (B3 minus B4), with an exploratory paired-bootstrap interval of −8.0 to +9.4 pp. This does not establish which bracket benefits more from the extra cards.

Adeline and Paladin show weaker early relative performance in combined B4, but their fresh T4 reversals did not replicate. Arcane Denial's original T4 reversal also did not replicate. Eladamri's Call retains a B4-leaning Drawn effect. Its raw effect difference is −11.0 pp, exploratory interval −19.6 to −2.7 pp. This is a selected comparison among many cards and metrics, without multiplicity correction.

The combined report contains 100 cards, 97 with a rank sum. 98 meet 100 Drawn and 40 T4 in both brackets. Temple Garden has 99 B4 Drawn, and the commander is never naturally drawn. Played ranks for Flare and Flawless are still below the minimum in at least one bracket.

## Recorded events in the fresh batch only

The observer counted existing events after each game without changing decisions or random draws. Counts are events, not games. The same game can contain many events.

| Recorded event | B3 | B4 |
|---|---:|---:|
| Opponent wipe | 98 | 24 |
| Pilot permanents lost to targeted removal | 333 | 168 |
| Pilot permanents lost to enemy wipe | 387 | 168 |
| Opponent combo attempt | 11 | 191 |
| Pilot combo answer | 0 | 23 |
| Sentinel extra draw | 131 | 96 |

Mean final round was 8.50 in B3 and 7.48 in B4. Early (rounds 1–4) targeted losses were 66 and 68 respectively. Early recorded wipes were 19 and 4. The models therefore support the board-wipe part of the hypothesis and show much greater recorded combo pressure in B4. They do not show more targeted removal against the pilot in B4. Longer B3 games provide more exposure.

These are model event counts, not real-game frequencies. The two models do not log every named action identically. In particular, zero recorded pilot combo answers in B3 does not prove none occurred. Mana-spend events are not a complete count of removal or counters. No denominator for time with Sentinel on the battlefield or number of eligible opposing spells was recorded. The data cannot determine whether Sentinel draws enabled a particular answer.

## Next step

Keep the models unchanged for now. First align event definitions for attempted and resolved wipes, targeted removal, stack responses and combo attempts. Record legal opportunities and actual use, including Sentinel draw source and the answers subsequently available. Then test the user's real-game hypothesis with controlled pressure scenarios if requested. Do not infer card cuts from these comparisons.
