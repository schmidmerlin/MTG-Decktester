# Accepted expanded exploratory pool

Plan only. No full-pool games or win rates have been produced.

The pool contains 19 existing testboard cards, 25 additional selected
Game Changers and 38 researched cards. Teferi's Protection is already
on the testboard. Mox Amber is retained from the earlier pool because
it was neither explicitly selected out nor excluded. The 12 excluded
GCs remain documented in the pool manifest.

The initial design is 120 variants, eight cards exchanged per side,
40 B4 games per variant, no GC-count limits and exactly 36 land-capable
cards. All variants use the existing weighted opponent model.

The plan records inclusion counts, not observations. In the initial
selection every candidate appears, but the least included appears
in only three variants. Check actual Drawn and T4 N after simulation
and extend coverage as specified in docs/SWAP_TESTS.md.

The run is blocked pending implementation and targeted validation.
The 38 researched cards currently have Oracle metadata only. The
earlier combined pilot also has outstanding validation. Do not infer
readiness from metadata or a successful smoke game.

Run the plan with
`python3 projects/aragorn/tests/run_accepted_exploratory.py --out /tmp/accepted-plan --plan-only`.
