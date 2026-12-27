# Aragorn · B4 Game Changer swaps

The official 14 December 2026 list contains 59 Game Changers. Of these,
44 are Commander-legal and within Aragorn's WURG colour identity. Six are
already in the reference deck. Eight of the 38 alternatives were supported
by the pilot and tested. The other 30 remain explicitly pending in
`../../gc_pool.json`, with the missing rules identified per card.

The six incumbent slots were each replaced by each tested candidate.
All variants retain six GCs and obey the configured maximum of three
permanent fast-mana cards. Each of 48 variants had 120 attempts. The
reference used the same 720 seed positions. The run completed 6,476 valid
games and four technical limits. The reference won 158/720 (21.9%).

The paired comparison is the change in deck win rate against the unchanged
reference, averaged over the six replacement slots. See `paired_slots.csv`
for individual replacement pairs. Approximate 95% intervals are descriptive.
No candidate showed a clear positive difference in this run. The pilot is
heuristic and these results do not establish that the untested candidates
are weaker. No deck changes were made.

[Report](report.html) · [Cards](cards.csv) · [Sources](sources.csv) ·
[Paired slots](paired_slots.csv) · [Configuration](run.json) ·
[Variants](selection.json) · [Game-level data](games.jsonl.gz)

## Reproduction

```sh
PYTHONHASHSEED=0 python3 projects/aragorn/tests/run_gc_swap.py --out /tmp/gc-b4 --games-per-slot 120 --workers 4
python3 projects/aragorn/tests/report_gc_swap.py --run /tmp/gc-b4 --out /tmp/gc-b4-report
```

The game archive contains first-access and played-turn data, not a full
action log. The shared inspector shows available data and loads a Scryfall
image on demand. GC eligibility is distinct from pilot readiness. Do not
mark a card ready until its effects, costs and relevant decisions have
been implemented and tested. The fast-mana classification is an explicit
project mapping of the official category.
