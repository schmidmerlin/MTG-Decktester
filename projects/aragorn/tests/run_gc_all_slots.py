"""Exhaustive B4 Game Changer slot screen with matched Gemstone diagnostics."""
import argparse
import gzip
import json
import math
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import run_accepted_exploratory as adapter
from compact_randomswap import compact

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from pool_readiness import check_pool
from simulation_fingerprint import model_fingerprint, run_fingerprint

SELECTION_SEED = 20261230
SEED_START = 2026160000
VALID = {"win", "loss", "draw"}


def plan():
    slots = json.loads((ROOT / "projects/aragorn/slotgroups_b4.json").read_text())["overlays"][0]
    gc = {c["name"]: c for c in json.loads((ROOT / "projects/aragorn/gc_pool.json").read_text())["cards"]}
    main = set(adapter.base.engine.original_main)
    incoming, outgoing = slots["testboard"], slots["mainboard"]
    assert len(incoming) == 12 and len(outgoing) == 6
    assert set(outgoing) == {n for n in main if n in gc and gc[n]["eligible"]}
    assert all(n in gc and gc[n]["eligible"] and n not in main for n in incoming)
    assert "Arcane Signet" in main and "Spire Garden" not in main
    land = adapter.base.is_land
    assert sum(map(land, main)) == 36
    variants = []
    def add(new, old, kind, compensate=False):
        removed = [old] + (["Arcane Signet"] if compensate else [])
        added = [new] + (["Spire Garden"] if compensate else [])
        deck = (main - set(removed)) | set(added)
        count = sum(n in gc and gc[n]["eligible"] for n in deck)
        fast = sum(n in gc and gc[n]["permanent_fast_mana"] for n in deck)
        assert len(deck) == 99 and count == 6 and fast <= 3
        variants.append(dict(id=len(variants), removed=removed, added=added,
                             incoming=new, outgoing=old, kind=kind,
                             lands=sum(map(land, deck)), gc=count, fast_mana=fast))
    for new in incoming:
        for old in outgoing:
            kind = ("gemstone_compensated" if old == "Gemstone Caverns" else
                    "cradle_land_loss" if old == "Gaea's Cradle" else "one_for_one")
            add(new, old, kind, old == "Gemstone Caverns")
    for new in ("Chrome Mox", "Jeska's Will"):
        add(new, "Gemstone Caverns", "gemstone_only")
    random.Random(SELECTION_SEED).shuffle(variants)
    return variants, incoming, outgoing


def paired(pairs):
    """Pairs contain (candidate outcome, reference outcome); exclude incomplete pairs."""
    counts = Counter()
    for a, b in pairs:
        if a not in VALID or b not in VALID:
            counts["excluded"] += 1
            continue
        x, y = int(a == "win"), int(b == "win")
        counts["n"] += 1
        counts["candidate_wins"] += x
        counts["reference_wins"] += y
        counts["candidate_only"] += int(x > y)
        counts["reference_only"] += int(y > x)
    n = counts["n"]
    if not n:
        return dict(counts, delta_pp=None, lo=None, hi=None)
    d = (counts["candidate_only"] - counts["reference_only"]) / n
    se = math.sqrt(max(0, (counts["candidate_only"] + counts["reference_only"] - n*d*d)
                           / (n * (n-1)))) if n > 1 else 0
    return dict(counts, candidate_wr=100*counts["candidate_wins"]/n,
                reference_wr=100*counts["reference_wins"]/n,
                delta_pp=100*d, lo=100*(d-1.96*se), hi=100*(d+1.96*se))


def job(args):
    v, seed_index = args
    return adapter.base.engine.task(("B4", v, seed_index))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 32:
        p.error("games 1–300 and workers 1–32 required")
    variants, incoming, outgoing = plan()
    validation = check_pool(ROOT, [*incoming, "Spire Garden"],
                            ["tools/card_rules_registry.json", "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:
        p.exit(2, json.dumps(validation, indent=2, ensure_ascii=False) + "\n")
    settings = dict(pilot="accepted-expanded", method="exhaustive_gc_slots",
                    games=a.games, land_policy="Gemstone compensated; Cradle not compensated",
                    seed_start=SEED_START, selection_seed=SELECTION_SEED)
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    fingerprint = run_fingerprint(model["model_sha256"], variants,
                                  dict(start=SEED_START, count=a.games), dict(max_games=a.games))
    a.out.mkdir(parents=True, exist_ok=False)
    write = lambda path, obj: path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n")
    write(a.out / "selection.json", variants)
    config = dict(schema=1, status="planned" if a.plan_only else "running", bracket="B4",
                  model=model, run_sha256=fingerprint, games_per_variant=a.games,
                  incoming=incoming, outgoing=outgoing, seed_start=SEED_START,
                  validation=validation, baseline_lands=36, results=[])
    write(a.out / "run.json", config)
    if a.plan_only:
        print("Planned", len(variants), "variants", flush=True)
        return
    baseline = dict(id=-1, removed=[], added=[])
    reference = {}
    with gzip.open(a.out / "games.jsonl.gz", "wt", encoding="utf8", compresslevel=5) as f, Pool(a.workers) as workers:
        for i, v in enumerate([baseline, *variants]):
            outcomes = {}
            jobs = ((v, SEED_START+j) for j in range(a.games))
            for r in workers.imap(job, jobs, chunksize=1):
                f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                if r["outcome"] == "error":
                    config["status"] = "failed"
                    config["error"] = r.get("error")
                    write(a.out / "run.json", config)
                    raise RuntimeError(r.get("error"))
                outcomes[r.get("seed")] = r["outcome"]
            if len(outcomes) != a.games:
                raise RuntimeError("Missing or duplicate seeds")
            if v["id"] == -1:
                reference = outcomes
                config["baseline"] = dict(Counter(outcomes.values()))
            else:
                config["results"].append(dict(id=v["id"], outcomes=dict(Counter(outcomes.values())),
                    paired=paired((outcomes[s], reference[s]) for s in reference)))
            write(a.out / "run.json", config)
            print(f"{i}/{len(variants)} {v.get('incoming','baseline')} {v.get('outgoing','')}", flush=True)
    config["status"] = "finished"
    write(a.out / "run.json", config)


if __name__ == "__main__":
    main()
