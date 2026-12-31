# Gandalf B3 corrected random-swap report

This report supersedes the first presentation of the draw-300 run. The
original games were replayed with identical seeds, cuts, seats and pilot.
Every replay matched the original outcome and observed card sets. No replay
is counted twice. The replay recovered tutor, fetch and selection access.

The original 11,232 swap games included 44 turn limits. These are excluded
from the metric denominators. A further 25 games supplied the missing valid
draws, leaving each of the 12 candidates at exactly 300 valid Drawn
observations. The independent 300-game baseline is reported separately.

Drawn includes retained opening hands, natural draws and fetches. Played
includes casts, lands played and fetched lands. T4 uses the fourth own turn.
Tutor access is separately measured and is included in Played if cast.
Selection and bounce are tracked separately in sources.csv. Cards count
at most once per metric per game. Limits are not losses.

Ranks use competition ties and N >= 20. Rank sum requires all three ranks;
the commander has no Drawn or T4 rank. Intervals are 95% Wilson intervals.
All 112 cards are included in the combined table. Conditional win rates
are descriptive and do not identify causal swap improvements.

The original raw games, source hashes and seed schedule remain in the parent
result directory. The 25 extension games are in extensions.jsonl.gz.
