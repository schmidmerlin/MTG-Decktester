# Aragorn B4 block exploration

4276 attempts, 350 blocks, target mean Drawn 2.
All 82 testboard cards must reach Drawn N ≥ 100 and T4 N ≥ 40.
The run uses ten random swaps preserving land count, with uniform priority for
undercovered cards and random covered fillers. No outcome-based selection.
See run.json for exact configuration, block history and selection.json for lists.
Raw report-relevant game records are in raw/*.jsonl.gz.
Previous cohorts remain separate. No deck changes are approved.

Reproduce with `python projects/aragorn/tests/run_block_exploratory.py --out /tmp/aragorn-block2 --workers 8 --batch 4 --threshold 2 --max-games 20000`.

To reproduce the provisional tags before packaging, run
`OPENBLAS_NUM_THREADS=1 python projects/aragorn/tests/regress_accepted_exploratory.py --run /tmp/aragorn-block2 --out /tmp/aragorn-block2/regression`.
The regression requires NumPy and SciPy. Run package_block_exploratory.py with
--run, --dest and --pages after the simulation and regression.
