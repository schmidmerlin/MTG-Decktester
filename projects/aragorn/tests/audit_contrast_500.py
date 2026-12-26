"""Audit existing removal/wipe events by replaying the exact 500 paired seeds."""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_contrast_500 as runner
from bridge import Adapter

original = Adapter.roundtrip
events = None


def capture(t, *args, **kwargs):
    global events
    result = original(t, *args, **kwargs)
    events = Counter()
    for e in t.log:
        period = "early" if e.get("round", 99) <= 4 else "later"
        if e["event"] == "wipe" and e.get("player") != 0:
            events[period + ":opponent_wipe"] += 1
        elif e["event"] == "loss":
            owner, actor, cause = e.get("owner"), e.get("actor", 0), e.get("cause")
            if owner == 0 and actor != 0:
                events[period + ":pilot_loss_" + str(cause)] += 1
            if actor != 0 and owner != actor and cause == "removal":
                target = "pilot" if owner == 0 else "other"
                events[period + ":opponent_removal_to_" + target] += 1
    return result


Adapter.roundtrip = capture


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    reference = {b: [json.loads(l) for l in (args.reference / (b + ".jsonl")).open()] for b in ("B3", "B4")}
    totals = {b: Counter() for b in reference}
    with Pool(4) as pool:
        jobs = ((b, j) for j in range(runner.START, runner.START + runner.GAMES) for b in reference)
        for b, j, game, counts in pool.imap(replay, jobs, chunksize=2):
            if game != reference[b][j - runner.START]:
                raise ValueError("Replay mismatch")
            totals[b].update(counts)
    with args.out.open("x") as f:
        json.dump(totals, f, indent=2)


def replay(item):
    b, j = item
    _, game = runner.task(item)
    return b, j, json.loads(json.dumps(game)), dict(events or {})


if __name__ == "__main__":
    main()
