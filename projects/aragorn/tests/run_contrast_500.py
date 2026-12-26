"""Fresh matched 500-game B3/B4 samples on the current shared model."""
import argparse
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_b3
import run_current

START = 2000
GAMES = 500


def task(item):
    bracket, index = item
    game = (run_b3.one if bracket == "B3" else run_current.one)(index)
    return bracket, game


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    counts = {b: Counter() for b in ("B3", "B4")}
    with (args.out / "B3.jsonl").open("x") as a, (args.out / "B4.jsonl").open("x") as b, Pool(4) as pool:
        files = {"B3": a, "B4": b}
        jobs = ((bracket, j) for j in range(START, START + GAMES) for bracket in files)
        for bracket, game in pool.imap(task, jobs, chunksize=2):
            counts[bracket][game["outcome"]] += 1
            files[bracket].write(json.dumps(game) + "\n")
    print(json.dumps(counts))
    if any(c.get("error", 0) or c.get("limit", 0) for c in counts.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
