"""Paired cumulative B4 versions, compared to their immediate predecessor."""
import argparse
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import run_accepted_exploratory as adapter
from compact_randomswap import compact
from run_gc_all_slots import paired, job
from pool_readiness import check_pool
from simulation_fingerprint import model_fingerprint, run_fingerprint

ROOT = Path(__file__).resolve().parents[3]
PAIRS = [
    ("Aura Shards", "Jeska's Will"),
    ("Bloom Tender", "Spellseeker"),
    ("Mass Appeal", "Éowyn, Shieldmaiden"),
    ("Welcoming Vampire", "Finale of Devastation"),
    ("Kinnan, Bonder Prodigy", "Imperial Recruiter"),
]
START = 2026300000

def versions():
    main = set(adapter.base.engine.original_main)
    result = [dict(id=0, removed=[], added=[], step=None)]
    removed, added = [], []
    for old, new in PAIRS:
        assert old in main and new not in main
        main.remove(old)
        main.add(new)
        removed.append(old)
        added.append(new)
        assert len(main) == 99
        result.append(dict(id=len(result), removed=removed.copy(), added=added.copy(),
                           step=dict(out=old, in_=new)))
    return result

def run(out, games, workers):
    plan = versions()
    validation = check_pool(ROOT, [b for _, b in PAIRS],
                            ["tools/card_rules_registry.json", "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:
        raise RuntimeError(json.dumps(validation))
    settings = dict(pilot="accepted-expanded", method="cumulative adjacent paired B4",
                    games=games, seed_start=START)
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(status="running", bracket="B4", games_per_version=games,
                    seed_start=START, versions=plan, model=model, validation=validation,
                    run_sha256=run_fingerprint(model["model_sha256"], plan,
                                              dict(start=START, count=games), settings))
    def save():
        (out / "run.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n")
    save()
    previous = None
    manifest["results"] = []
    try:
        with Pool(workers) as pool, gzip.open(out/"games.jsonl.gz", "wt", encoding="utf8", compresslevel=5) as f:
            for v in plan:
                outcomes = {}
                for r in pool.imap(job, ((v, START+j) for j in range(games)), chunksize=1):
                    if r["outcome"] == "error":
                        raise RuntimeError(r.get("error"))
                    f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                    outcomes[r["seed"]] = r["outcome"]
                if len(outcomes) != games:
                    raise RuntimeError("Missing or duplicate seeds")
                entry = dict(id=v["id"], outcomes=dict(Counter(outcomes.values())))
                if previous is not None:
                    entry["adjacent"] = paired((outcomes[s], previous[s]) for s in previous)
                manifest["results"].append(entry)
                save()
                print("Completed V", v["id"], entry, flush=True)
                previous = outcomes
        manifest["status"] = "finished"
    except BaseException:
        manifest["status"] = "interrupted"
        raise
    finally:
        save()

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 16:
        p.error("games must be 1–300 and workers 1–16")
    run(a.out, a.games, a.workers)
