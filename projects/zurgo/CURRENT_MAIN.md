# Current Zurgo main

Use [current_main.json](current_main.json) as the reference for new Zurgo
tests. The final 36-land B4 build was tested in the
[combined N300 run](results/2027-01-01-b4-final-stride-sephiroth-n300/manifest.json).

The user accepted these changes.

| In | Out |
|---|---|
| Bolas's Citadel | Firebender Ascension |
| Jeska's Will | Gravecrawler |
| Gamble | Sephiroth, Fabled SOLDIER |
| Stridehangar Automaton | Talisman of Hierarchy |
| Sephiroth, Fabled SOLDIER | Mondrak, Glory Dominus |
| Winota, Joiner of Forces | Skullclamp |
| Ranger-Captain of Eos | Teferi's Protection |

The last two swaps were approved after the sequential N500 test on
2027-01-02. The confirmed main retains Warren Soultrader. Zulaport Cutthroat
was used in the subsequent test reference and has not been approved here.

Compared with the [2026-12-31 Gamble baseline](results/2026-12-31-b4-gamble-baseline-n500/manifest.json),
the net changes are Stridehangar for Talisman of Hierarchy, Sephiroth for
Mondrak, Winota for Skullclamp, and Ranger-Captain for Teferi's Protection.
The earlier Bolas, Jeska's Will and Gamble changes are already in that baseline.

Zurgo Stormrender remains the commander. The previous Gamble version is
recorded in the [N500 baseline](results/2026-12-31-b4-gamble-baseline-n500/manifest.json).
Historical experiment lists and the original submitted deck are preserved.
Existing historical runners retain their original references. New experiments
should load current_main.json explicitly.
