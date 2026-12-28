"""Incremental fixed-deck B4 collection. Execute only with --execute."""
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
from package_events import PackageEvents, observe_casts
from simulation_fingerprint import model_fingerprint

BASE = dict(id=-1, removed=[], added=[])
SETTINGS = dict(schema=2, method="cast boundary deltas", swaps=0,
                bracket="B4", pilot="accepted-expanded", seed_mapping="legacy index")


def collect(index):
    rec = PackageEvents()
    with observe_casts(bridge.Hero, rec):
        result = adapter.base.engine.task(("B4", BASE, index))
    row = dict(schema=2, game_id=index, bracket="B4", seed=result.get("seed"),
               outcome=result["outcome"], events=rec.events)
    if result.get("error"):
        row["error"] = result["error"]
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--target", type=int, choices=[2000, 5000], required=True)
    p.add_argument("--start", type=int, default=130000)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if a.start < 0 or not 1 <= a.workers <= 8:
        p.error("Invalid start or worker count")
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", SETTINGS)
    manifest_path = a.out / "run.json"
    completed = 0
    counts = Counter()
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text())
        if old["model"]["model_sha256"] != model["model_sha256"] or old["start"] != a.start:
            p.error("Model or seed schedule changed. Use a new output directory.")
        if old["status"] != "finished":
            p.error("Previous batch incomplete. Inspect it before resuming.")
        completed = old["completed"]
        counts.update(old["counts"])
        for name in old["shards"]:
            if not (a.out / name).exists():
                p.error("Missing shard " + name)
        shards = old["shards"]
    else:
        if a.out.exists() and any(a.out.iterdir()):
            p.error("Output directory is not empty")
        shards = []
    if completed > a.target:
        p.error("Cannot reduce sample")
    print(json.dumps(dict(status="execute" if a.execute else "plan_only",
                          completed=completed, target=a.target, new_games=a.target-completed)), flush=True)
    if not a.execute or completed == a.target:
        return
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = dict(status="running", model=model, start=a.start, completed=completed,
                    counts=dict(counts), shards=shards[:])
    def save():
        tmp = a.out / "run.json.tmp"
        tmp.write_text(json.dumps(manifest, indent=2) + "\n")
        tmp.replace(manifest_path)
    save()
    shard = f"games-{completed:06d}-{a.target:06d}.jsonl.gz"
    try:
        with gzip.open(a.out / shard, "xt", encoding="utf8", compresslevel=5) as f, Pool(a.workers) as pool:
            for row in pool.imap(collect, range(a.start+completed, a.start+a.target), chunksize=2):
                f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")
                counts[row["outcome"]] += 1
                if row["outcome"] == "error":
                    raise RuntimeError(row.get("error", "Game error"))
        manifest.update(status="finished", completed=a.target, counts=dict(counts), shards=shards+[shard])
    except BaseException:
        manifest.update(status="interrupted", counts=dict(counts), partial_shard=shard)
        raise
    finally:
        save()
    print(json.dumps(dict(completed=a.target, counts=counts)), flush=True)


if __name__ == "__main__":
    main()
