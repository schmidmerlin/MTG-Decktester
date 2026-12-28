"""Individual B4 swaps across all nonland slots, plus Jeska's Will GC diagnostics."""
import argparse
import gzip
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_gc_all_slots import ROOT, adapter, check_pool, model_fingerprint, run_fingerprint, paired, job, compact

SEED_START = 2026200000
ORDER_SEED = 20261229
VALID = {"win", "loss", "draw"}


def plan():
    project = ROOT / "projects/aragorn"
    incoming = [c["name"] for c in json.loads((project / "qualified_pool_b4.json").read_text())["cards"]]
    main = set(adapter.base.engine.original_main)
    land = adapter.base.is_land
    slots = sorted(n for n in main if not land(n))
    gc = {c["name"] for c in json.loads((project / "gc_pool.json").read_text())["cards"] if c["eligible"]}
    gc_slots = sorted(main & gc)
    jeska = "Jeska's Will"
    assert len(incoming) == 15 and len(slots) == 63 and len(gc_slots) == 6
    assert len(main) == 99 and sum(map(land, main)) == 36
    assert not set(incoming) & (main | gc) and jeska in gc
    assert "Arcane Signet" in main and "Spire Garden" not in main and not land(jeska)
    variants = []
    rng = random.Random(ORDER_SEED)
    for new in incoming:
        outgoing = slots.copy()
        rng.shuffle(outgoing)
        for old in outgoing:
            variants.append(dict(id=len(variants), incoming=new, outgoing=old, mode="individual",
                                 removed=[old], added=[new], lands=36))
    for old in gc_slots:
        for compensate in (False, True):
            removed = [old] + (["Arcane Signet"] if compensate else [])
            added = [jeska] + (["Spire Garden"] if compensate else [])
            deck = main - set(removed) | set(added)
            assert len(deck) == 99 and len(deck & gc) == 6
            variants.append(dict(id=len(variants), incoming=jeska, outgoing=old,
                                 mode="jeska_plus_land" if compensate else "jeska_only",
                                 removed=removed, added=added, lands=sum(map(land, deck))))
    return incoming, slots, gc_slots, variants


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 32:
        p.error("games 1–300 and workers 1–32 required")
    incoming, slots, gc_slots, variants = plan()
    validation = check_pool(ROOT, [*incoming, "Jeska's Will", "Spire Garden"],
                            ["tools/card_rules_registry.json", "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:
        p.exit(2, json.dumps(validation, indent=2, ensure_ascii=False)+"\n")
    settings = dict(method="all_nonland_individual_and_jeska_gc", games=a.games, seed_start=SEED_START,
                    order_seed=ORDER_SEED, pilot="accepted-expanded",
                    land_policy="Individual swaps preserve lands; Jeska also tested with and without Signet to Spire.")
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    fingerprint = run_fingerprint(model["model_sha256"], variants, dict(start=SEED_START, count=a.games),
                                  dict(max_games=a.games))
    def write(name, data):
        tmp = a.out / (name+".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
        tmp.replace(a.out / name)
    if a.resume:
        config = json.loads((a.out / "run.json").read_text())
        if config["run_sha256"] != fingerprint:
            p.error("Cannot resume with changed model or settings")
        assert json.loads((a.out / "selection.json").read_text()) == variants
    else:
        a.out.mkdir(parents=True, exist_ok=False)
        config = dict(schema=1, status="planned" if a.plan_only else "running", bracket="B4",
                      model=model, run_sha256=fingerprint, games_per_variant=a.games,
                      incoming=incoming, nonland_slots=slots, gc_slots=gc_slots, seed_start=SEED_START,
                      validation=validation, completed_shards=[], results=[])
        write("selection.json", variants)
        write("run.json", config)
    if a.plan_only:
        print(len(variants), "variants", flush=True)
        return
    config["status"] = "running"
    write("run.json", config)
    baseline = dict(id=-1, removed=[], added=[])
    reference = {}
    def read_reference():
        with gzip.open(a.out / "games-baseline.jsonl.gz", "rt", encoding="utf8") as f:
            return {r["seed"]: r["outcome"] for r in map(json.loads, f)}
    def shard(name, batch, pool, ref):
        path = a.out / ("games-"+name+".jsonl.gz")
        temp = a.out / ("games-"+name+".partial.gz")
        results = []
        with gzip.open(temp, "wt", encoding="utf8", compresslevel=5) as f:
            for v in batch:
                outcomes = {}
                for r in pool.imap(job, ((v, SEED_START+j) for j in range(a.games)), chunksize=1):
                    f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                    if r["outcome"] == "error":
                        raise RuntimeError(r.get("error"))
                    outcomes[r["seed"]] = r["outcome"]
                if len(outcomes) != a.games:
                    raise RuntimeError("Missing or duplicate seeds")
                if v["id"] == -1:
                    ref.update(outcomes)
                else:
                    results.append(dict(id=v["id"], outcomes=dict(Counter(outcomes.values())),
                                        paired=paired((outcomes[s], ref[s]) for s in ref)))
        temp.replace(path)
        return results
    batches = [("baseline", [baseline])] + [
        (f"{i:02d}", [v for v in variants if v["incoming"] == n])
        for i,n in enumerate([*incoming, "Jeska's Will"])]
    try:
        with Pool(a.workers) as pool:
            for name, batch in batches:
                if name in config["completed_shards"]:
                    if name == "baseline":
                        reference = read_reference()
                    continue
                if name != "baseline" and not reference:
                    reference = read_reference()
                results = shard(name, batch, pool, reference)
                if name == "baseline":
                    config["baseline"] = dict(Counter(reference.values()))
                else:
                    config["results"].extend(results)
                config["completed_shards"].append(name)
                write("run.json", config)
                print("Completed", name, batch[0].get("incoming", "baseline"),
                      len(config["results"]), "/", len(variants), flush=True)
        config["status"] = "finished"
    except BaseException:
        config["status"] = "interrupted"
        raise
    finally:
        write("run.json", config)


if __name__ == "__main__":
    main()
