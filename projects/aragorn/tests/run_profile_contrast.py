"""Repeat the 500-seed contrast with colour-aware opponent event counts."""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_b3
import run_current
from bridge import Adapter, Hero

class BoardBudgetExceeded(RuntimeError):
    pass

_original_combat = Hero.combat
def guarded_combat(g):
    if len(g.board) > 200:
        raise BoardBudgetExceeded("pilot board exceeds 200 permanents")
    return _original_combat(g)

Hero.combat = guarded_combat
_original = Adapter.roundtrip
_last_events = None

def capture(t, *args, **kwargs):
    global _last_events
    result = _original(t, *args, **kwargs)
    counts = Counter()
    for e in t.log:
        if e.get("player") != 0 and e["event"] == "opponent_spell":
            counts["cast_" + e["kind"]] += 1
        if e["event"] == "wipe" and e.get("player") != 0:
            counts["resolved_wipe"] += 1
        if e["event"] == "loss" and e.get("owner") == 0 and e.get("actor") != 0:
            counts["pilot_loss_" + e.get("cause", "unknown")] += 1
        if e["event"] == "loss" and e.get("actor") != 0 and e.get("actor") != e.get("owner") and e.get("cause") == "removal":
            counts["targeted_to_" + ("pilot" if e.get("owner") == 0 else "other")] += 1
    _last_events = dict(counts)
    return result

Adapter.roundtrip = capture

def task(job):
    global _last_events
    bracket, index = job
    _last_events = None
    game = (run_b3.one if bracket == "B3" else run_current.one)(index)
    if game["outcome"] == "error" and "BoardBudgetExceeded:" in game.get("error", ""):
        game = dict(seed=game["seed"], seat=game.get("seat"), outcome="limit",
                    route="technical_board_budget")
    return bracket, game, _last_events or {}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    outcomes = {b: Counter() for b in ("B3", "B4")}
    events = {b: Counter() for b in outcomes}
    with (args.out/"B3.jsonl").open("x") as a, (args.out/"B4.jsonl").open("x") as b, Pool(4) as pool:
        files = dict(B3=a, B4=b)
        jobs = ((bracket, j) for j in range(2000, 2500) for bracket in files)
        for bracket, game, counts in pool.imap(task, jobs, chunksize=2):
            outcomes[bracket][game["outcome"]] += 1
            events[bracket].update(counts)
            files[bracket].write(json.dumps(game) + "\n")
    (args.out/"events.json").write_text(json.dumps(events, indent=2))
    print(json.dumps(outcomes), flush=True)
    if any(c.get("error", 0) or c.get("limit", 0) for c in outcomes.values()):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
