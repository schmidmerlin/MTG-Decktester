# Rotating B4 exploratory swaps

5552 attempts, {'loss': 4561, 'win': 985, 'limit': 6}. 82/82 testboard cards meet the targets.

Four natural draws per visit trigger rotation. Results accumulate across visits. Eight active swaps at most, fixed land count, up to eight games in flight. Only observations drive the sampler. Each visit can exceed four draws.

See comparison/ for equal-budget holdout agreement and mainboard removal exposure. The holdout is not ground truth. The previous fixed cohort remains unchanged. No card changes are approved. Full raw records are in raw/*.jsonl.gz.
