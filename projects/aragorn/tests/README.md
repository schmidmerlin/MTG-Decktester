# Aragorn-Prüfungen

Hier deckbezogene Tests, Eingabedateien und reproduzierbare Laufkonfigurationen ablegen. Gemeinsame Kartenregeln und Tests bleiben im gemeinsamen Code. Die aktive Deckliste steht in ../deck.txt.

## Exploratory swaps with draw provenance

The expanded testboard is listed in `../testboard.json` and mirrored in the
[Testboard] section of `../deck.txt`. Main and commander stay unchanged.

From the repository root:

```sh
PYTHONHASHSEED=0 python3 projects/aragorn/tests/run_randomswap.py --variants 64 --games 48 --workers 4 --out /tmp/aragorn-run
python3 projects/aragorn/tests/report_randomswap.py /tmp/aragorn-run /tmp/aragorn-report
python3 projects/aragorn/tests/compact_randomswap.py /tmp/aragorn-run /tmp/aragorn-games.jsonl.gz
```

The seed selects five distinct main cards and five distinct testboard cards
uniformly for each variant, including lands. Commander is fixed. Each
variant has 48 attempts per bracket and the unchanged reference has 48.
The B3 and B4 runs share game indices and seat schedules, with their own
weighted opponent pools. Variants use disjoint game seeds. A 15-second
per-game watchdog and existing board budget are technical limits, reported
separately and excluded from win rates. Results from other runs are not
pooled. A resume requires identical code and configuration.

Draw provenance records first access as opening, normal, extra, or tutor,
with turn, ordinal (opening cards occupy the first positions), and source
when available. A tutor is not a draw. The compact archive preserves the
first-access and played-turn data used in the report for each game. Missing
cards were neither accessed nor played. Extra draws are not automatically
discounted. The report is descriptive, and multi-card swaps do not isolate
individual causal effects.

The pilot remains heuristic. Opponent libraries and stack are abstract;
Chaos Warp replacement, equipment use, transformed combat and some
interaction timing are approximations. In particular, Skullclamp prioritises
immediately expendable tokens. Consult source counts before interpreting
a low Played WR or an unplayed reactive card.
