# Gandalf V4 · B3 swap review

The locked V4 remains unchanged. The six independent swaps used the same 300 seeds and seats, with one shared reference. Each arm has 299 valid games and one round limit. The 12 additional diagnostic games are excluded from the comparison.

## Results

| Incoming | Outgoing | Wins | Valid WR | Paired delta | 95% interval |
|---|---|---:|---:|---:|---:|
| Baseline | — | 154 | 51.51% | — | — |
| Relentless Assault | Kitsa | 157 | 52.51% | +1.00 pp | −2.28 to +4.28 |
| Relentless Assault | Mana Sculpt | 155 | 51.84% | +0.33 pp | −1.64 to +2.30 |
| Relentless Assault | Relic of Legends | 153 | 51.17% | −0.33 pp | −2.30 to +1.64 |
| Sol Ring | Kitsa | 148 | 49.50% | −2.01 pp | −5.22 to +1.20 |
| Sol Ring | Mana Sculpt | 154 | 51.51% | 0.00 pp | −2.63 to +2.63 |
| Sol Ring | Relic of Legends | 159 | 53.18% | +1.67 pp | −0.50 to +3.84 |

All paired intervals include zero. Sol Ring for Relic of Legends is the most promising candidate, with a meaningful role comparison between early acceleration and legendary colour fixing. Relentless Assault for Kitsa has an uncertain positive estimate and loses a Wizard and spell-copy engine. No swap is approved by this report.

## Behaviour and limits

Relentless Assault was added to the deck-local pilot with a postcombat policy that waits for a surviving tapped attacker. It untaps creatures that attacked and schedules an additional combat and main phase when it resolves during a main phase. Deterministic tests cover untapping, phase restrictions and actual casting. Sol Ring uses the existing one-mana artifact and two-colourless-mana source. A real payment test checks its output. Diagnostic logs show two Assault casts and three Sol Ring casts across six games per card. These small logs cannot establish strength.

Mana Sculpt had 17.50% Played WR (N=40) in the earlier B4 baseline. In this B3 cohort it has 48.51% (N=101), versus 59.12% Drawn WR (N=433). Seed-level access traces are in mana_sculpt_trace.csv. The counter is held for response windows, competes with other counters and requires two blue mana. Deterministic tests cover insufficient mana and the Wizard-dependent delayed mana. The trace records access and outcome, and does not establish why each response was selected. The conditional Played sample can overrepresent difficult games.

Drawn includes retained opening, natural draws and successful fetch targets. Played includes casts and lands. Tutor access is recorded separately from access events marked tutor. The runner did not record commander Played, so it is shown as unavailable. Tutor costs and detailed response reasons were not collected. Limits are excluded from rates. Per-card values pool compatible arms with the card in the starting deck.

The calibrated B3 and B4 opponent profiles have different settings. The high B3 baseline compared with prior B4 results should not be read as a real-world Commander win rate.

## Next steps

1. Retain V4 pending a decision. Consider a targeted B3 confirmation of Sol Ring for Relic if the result would change the deck.
2. If combat finishers remain a priority, inspect Assault timing and surviving attackers in a targeted diagnostic before another swap.
3. Investigate B3/B4 opponent calibration separately if absolute win rates are important to the decision.
