"""Collect package context on the current fixed deck. Plans unless --execute."""
import argparse
from collections import Counter
import gzip
import json
from multiprocessing import Pool
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import run_accepted_exploratory as adapter
import bridge
from package_context import PackageContext, observe_packages
from simulation_fingerprint import model_fingerprint

BASE = dict(id=-1, removed=[], added=[])


def collect(job):
    bracket, index = job
    recorder = PackageContext("Aragorn, the Uniter")
    with observe_packages(bridge.Hero, recorder):
        result = adapter.base.engine.task((bracket, BASE, index))
    row = recorder.result(index, bracket, result["outcome"])
    row["seed"] = result.get("seed")
    if result.get("error"):
        row["error"] = result["error"]
    # Preserve access information for later opportunity analyses.
    if result["outcome"] in ("win", "loss", "draw"):
        row["access"] = result["access"]
        row["played"] = {n: x["played"] for n, x in result["records"].items()
                         if x["played"] is not None}
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bracket", choices=["B3", "B4", "both"], default="both")
    p.add_argument("--games", type=int, default=100, help="Games per bracket, 1–300")
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--out", type=Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 8 or a.start < 0:
        p.error("Invalid games, workers or start")
    if a.execute and not a.out:
        p.error("--execute requires --out")
    brackets = ["B3", "B4"] if a.bracket == "both" else [a.bracket]
    settings = dict(schema=1, method="first-cast board snapshots", swaps=0,
                    start=a.start, games_per_bracket=a.games)
    if not a.execute:
        print(json.dumps(dict(status="plan_only", brackets=brackets, **settings), indent=2))
        return
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(status="running", settings=settings,
                    models={b: model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py",
                                                 b, settings) for b in brackets})
    def save():
        (a.out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    save()
    counts = {b: Counter() for b in brackets}
    try:
        with gzip.open(a.out / "games.jsonl.gz", "xt", encoding="utf8") as f, Pool(a.workers) as pool:
            jobs = ((b, i) for i in range(a.start, a.start+a.games) for b in brackets)
            for row in pool.imap(collect, jobs, chunksize=1):
                counts[row["bracket"]][row["outcome"]] += 1
                f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")
                if row["outcome"] == "error":
                    raise RuntimeError(row.get("error", "Simulation error"))
        manifest["status"] = "finished"
    except BaseException:
        manifest["status"] = "interrupted"
        raise
    finally:
        manifest["counts"] = counts
        save()
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
