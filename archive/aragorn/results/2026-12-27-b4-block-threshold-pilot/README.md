# B4 block threshold pilot

Four runs of 1,200 attempted games each, with mean natural Drawn targets of 2, 4, 8 and 16 per added card per block. Ten random swaps preserve land count. Blocks reset to the original deck. A block is capped at 300 games and the final block at the remaining run budget. Eight-game batches can overshoot the target.

Selection seed 20261230. Game indices begin at 200000 in every run. Opponents and pilot are unchanged. Runs share seeds and are not independent replicates. All valid game records are included; limits are separately counted. No deck changes or new classification thresholds are approved.

Reproduce from the repository root with
`python projects/aragorn/tests/run_block_threshold_pilot.py --out /tmp/block-pilot --games 1200 --workers 8 --thresholds 2 4 8 16`
then
`python projects/aragorn/tests/report_block_threshold_pilot.py /tmp/block-pilot /tmp/block-pilot-report`.

The report contains all cards and three metrics. Each threshold folder contains the card statistics, block history, selections and compressed game records. The Pages copy excludes raw games.
