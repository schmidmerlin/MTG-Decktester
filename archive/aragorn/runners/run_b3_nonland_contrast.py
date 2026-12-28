"""Repeat the exact B4 nonland swap selection against calibrated B3 opponents."""
import argparse
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_all_nonland_swaps import ROOT, adapter, plan, SEED_START, paired, compact
from simulation_fingerprint import model_fingerprint, run_fingerprint

SOURCE = ROOT / "archive/aragorn/results/2026-12-28-b4-all-nonland-01"


def job(args):
    v, index = args
    return adapter.base.engine.task(("B3", v, index))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.workers <= 32:
        p.error("workers must be 1–32")
    old = json.loads((SOURCE / "run.json").read_text())
    selection = json.loads((SOURCE / "selection.json").read_text())
    incoming, slots, gc_slots, planned = plan()
    assert selection == planned and old["status"] == "finished" and old["games_per_variant"] == 300
    settings = dict(method="bracket_contrast_all_nonland", games=300, seed_start=SEED_START,
                    source_run=old["run_sha256"], pilot="accepted-expanded")
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B3", settings)
    prior = old["model"]["sources"]
    changed = [n for n, h in prior.items() if model["sources"].get(n) != h]
    if changed:
        p.error("B4 source inputs changed: " + ", ".join(changed))
    fingerprint = run_fingerprint(model["model_sha256"], selection,
                                  dict(start=SEED_START, count=300), dict(max_games=300))
    def write(name, obj):
        temp = a.out / (name+".tmp")
        temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n")
        temp.replace(a.out / name)
    if a.resume:
        cfg = json.loads((a.out / "run.json").read_text())
        if cfg["run_sha256"] != fingerprint:
            p.error("Cannot resume after changes to model or selection")
        assert json.loads((a.out / "selection.json").read_text()) == selection
    else:
        a.out.mkdir(parents=True, exist_ok=False)
        cfg = dict(schema=1, status="planned" if a.plan_only else "running", bracket="B3",
                   model=model, run_sha256=fingerprint, source_run=old["run_sha256"],
                   games_per_variant=300, seed_start=SEED_START, incoming=incoming,
                   gc_slots=gc_slots, completed_shards=[], results=[])
        write("selection.json", selection)
        write("run.json", cfg)
    if a.plan_only:
        print("Planned", len(selection), "variants and baseline")
        return
    def reference():
        with gzip.open(a.out / "games-baseline.jsonl.gz", "rt") as f:
            return {r["seed"]:r["outcome"] for r in map(json.loads, f)}
    def shard(name, variants, pool, ref):
        temp = a.out / ("games-"+name+".partial.gz")
        results = []
        with gzip.open(temp, "wt", encoding="utf8", compresslevel=5) as f:
            for v in variants:
                outcomes = {}
                for r in pool.imap(job, ((v, SEED_START+j) for j in range(300)), chunksize=1):
                    f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                    if r["outcome"] == "error":
                        raise RuntimeError(r.get("error"))
                    outcomes[r["seed"]] = r["outcome"]
                if len(outcomes) != 300:
                    raise RuntimeError("Missing or duplicate seeds")
                if v["id"] == -1:
                    ref.update(outcomes)
                else:
                    results.append(dict(id=v["id"], outcomes=dict(Counter(outcomes.values())),
                                        paired=paired((outcomes[s], ref[s]) for s in ref)))
        temp.replace(a.out / ("games-"+name+".jsonl.gz"))
        return results
    batches = [("baseline", [dict(id=-1, removed=[], added=[])])] + [
        (f"{i:02d}", [v for v in selection if v["incoming"] == n])
        for i,n in enumerate([*incoming, "Jeska's Will"])]
    ref = {}
    cfg["status"] = "running"
    write("run.json", cfg)
    try:
        with Pool(a.workers) as pool:
            for name, variants in batches:
                if name in cfg["completed_shards"]:
                    if name == "baseline":
                        ref = reference()
                    continue
                if name != "baseline" and not ref:
                    ref = reference()
                results = shard(name, variants, pool, ref)
                if name == "baseline":
                    cfg["baseline"] = dict(Counter(ref.values()))
                else:
                    cfg["results"].extend(results)
                cfg["completed_shards"].append(name)
                write("run.json", cfg)
                print("Completed", name, len(cfg["results"]), "/", len(selection), flush=True)
        cfg["status"] = "finished"
    except BaseException:
        cfg["status"] = "interrupted"
        raise
    finally:
        write("run.json", cfg)


if __name__ == "__main__":
    main()
