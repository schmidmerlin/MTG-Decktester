# Expanded pool validation

The accepted exploratory pool contains 82 candidates. The executable readiness
check finds a rule file and a passing targeted test for each candidate. Run
`python -m unittest discover -s projects/aragorn/tests -q` from the repository
root. The runner repeats the readiness check before starting a simulation.

The diagnostic cast probe recorded 81 casts and one land play without a
technical error. Reproduce with
`python projects/aragorn/tests/probe_accepted_pool.py --out /tmp/cast_probe.json`.
These forced games are diagnostics and do not contribute to performance data.

The simulator is a heuristic prototype. Opponent library searches and full
opponent card identities are abstracted, so Aven Mindcensor's search window is
available to explicit search actions but the current profiles do not model
individual searches. Delney's extra triggers cover selected pilot abilities.
Ragavan's treasure is tracked, while opposing exiled cards are not cast by the
pilot. These limitations may affect the corresponding card results.
