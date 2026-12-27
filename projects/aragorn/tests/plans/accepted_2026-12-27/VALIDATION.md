# Validation status

The full exploratory performance run has not been executed. The executable
readiness check currently covers 56 of 82 pool cards; 26 still require targeted
rule validation and, where necessary, implementation. Existing rules may
already cover some of those cards. A successful cast alone cannot certify them.

The diagnostic cast probe exercised all 82 candidates in separate short B4
games with supplied mana and legal additional-cost fixtures. It recorded 81
casts and one land play without a technical error. See cast_probe.json. These
games cannot be used for card performance estimates. The probe does not check
all effects, timing, targeting, or opponent responses.

Reproduce the probe from the repository root with
`python projects/aragorn/tests/probe_accepted_pool.py --out /tmp/cast_probe.json`.
Run `python -m unittest discover -s projects/aragorn/tests -q` for the tests.
The full runner refuses to start until every pool card passes the executable
readiness checks. Do not interpret the planned selection as completed games.
