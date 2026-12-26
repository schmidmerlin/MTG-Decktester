# Aragorn Bracket Contrast

The current 99-card main deck and commander were tested unchanged. The four sideboard cards were excluded. Each bracket uses 300 games, with 75 games per seat and the same 300 seeds. Opponent profiles differ by bracket.

B3 won 193/300 (64.3%); B4 won 123/300 (41.0%). There were no draws, limits or technical errors in the final runs. An earlier B3 attempt exposed an uninitialised opponent draw counter and a Cradle/Yavimaya mana attribution assertion. Both were corrected and the same seeds rerun. Failed attempts are excluded. The B4 run uses the same corrected pilot.

The B3 integration is technically usable for an exploratory comparison. The pilot and opponents remain heuristic, and this run does not establish full rules accuracy or bracket calibration. The B3 model is less specific than B4. Large effects can reflect selection and game state. Absolute effects include same-sign deviations and do not establish bracket sensitivity on their own.

97 of 100 cards have a rank sum under the exploratory N ≥ 20 rule. None meets the 100 Drawn / 40 T4 target in both brackets. The rankings are leads for further inspection, not cut recommendations. The commander has no natural Drawn/T4 observation.

## Reproduction

From the repository root with Python 3 and `PYTHONHASHSEED=0`:

```sh
export PYTHONHASHSEED=0
python3 projects/aragorn/tests/run_b3.py --games 300 --out /tmp/aragorn-b3.jsonl
python3 projects/aragorn/tests/run_current.py --games 300 --out /tmp/aragorn-b4.jsonl
python3 tools/bracket_contrast.py --b3 /tmp/aragorn-b3.jsonl --b4 /tmp/aragorn-b4.jsonl --b3-adapter projects/aragorn/tests/run_b3.py --out /tmp/aragorn-contrast
```

Output paths must be new. The JSON summary includes cohort fingerprints, outcomes and card-level measurements. CSV contains the detailed observations, including N and Wilson intervals. HTML contains the combined sortable effect table.
