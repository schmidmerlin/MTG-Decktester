"""Test the remaining B4 functional categories with isolated, matched swaps."""
import argparse
import gzip
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_gc_all_slots import ROOT, adapter, check_pool, model_fingerprint, run_fingerprint, paired, job, compact

CATEGORIES = (
    "Mana acceleration", "Card draw engines", "Tutors and creature access",
    "Creature support and threats", "Noncreature board support", "Persistent disruption",
)
SEED_START = 2026180000
ORDER_SEED = 20270101


def plan():
    project = ROOT / "projects/aragorn"
    groups = json.loads((project / "slotgroups_b4.json").read_text())["groups"]
    pool = {c["name"] for c in json.loads((project / "qualified_pool_b4.json").read_text())["cards"]}
    gc = {c["name"] for c in json.loads((project / "gc_pool.json").read_text())["cards"] if c["eligible"]}
    main = set(adapter.base.engine.original_main)
    selected, variants, incoming = [], [], []
    rng = random.Random(ORDER_SEED)
    for category in CATEGORIES:
        g = next(g for g in groups if g["name"] == category)
        ins, outs = g["testboard"], g["mainboard"]
        assert ins and outs and len(ins) == len(set(ins)) and len(outs) == len(set(outs))
        assert set(ins) <= pool and not set(ins) & (main | gc) and set(outs) <= main
        assert not any(adapter.base.is_land(n) for n in ins + outs)
        selected.append(dict(category=category, incoming=ins, outgoing=outs))
        incoming.extend(ins)
        pairs = [(a,b) for a in ins for b in outs]
        rng.shuffle(pairs)
        for new, old in pairs:
            deck = main - {old} | {new}
            assert len(deck) == 99 and len(deck & gc) <= 6
            variants.append(dict(id=len(variants), category=category, removed=[old], added=[new],
                                 incoming=new, outgoing=old, lands=sum(map(adapter.base.is_land, deck)),
                                 gc=len(deck & gc)))
    assert len(incoming) == len(set(incoming))
    return selected, variants, incoming


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=300)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 32:
        p.error("games 1–300 and workers 1–32 required")
    categories, variants, incoming = plan()
    validation = check_pool(ROOT, incoming, ["tools/card_rules_registry.json",
                                               "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:
        p.exit(2, json.dumps(validation, indent=2, ensure_ascii=False)+"\n")
    settings = dict(pilot="accepted-expanded", method="remaining_category_all_slots",
                    games=a.games, seed_start=SEED_START, order_seed=ORDER_SEED)
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    fingerprint = run_fingerprint(model["model_sha256"], variants,
                                  dict(start=SEED_START, count=a.games), dict(max_games=a.games))
    a.out.mkdir(parents=True, exist_ok=False)
    def write(name, data):
        (a.out / name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n")
    write("selection.json", variants)
    config = dict(schema=1, status="planned" if a.plan_only else "running", bracket="B4",
                  model=model, run_sha256=fingerprint, games_per_variant=a.games,
                  categories=categories, seed_start=SEED_START, validation=validation,
                  baseline_lands=36, results=[])
    write("run.json", config)
    if a.plan_only:
        print("Planned", len(variants), "variants")
        return
    reference = {}
    baseline = dict(id=-1, removed=[], added=[])
    with gzip.open(a.out / "games.jsonl.gz", "wt", encoding="utf8", compresslevel=5) as f, Pool(a.workers) as workers:
        for i, v in enumerate([baseline, *variants]):
            outcomes = {}
            for r in workers.imap(job, ((v, SEED_START+j) for j in range(a.games)), chunksize=1):
                f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                if r["outcome"] == "error":
                    config.update(status="failed", error=r.get("error"))
                    write("run.json", config)
                    raise RuntimeError(r.get("error"))
                outcomes[r["seed"]] = r["outcome"]
            if len(outcomes) != a.games:
                raise RuntimeError("Missing or duplicate seeds")
            if v["id"] == -1:
                reference = outcomes
                config["baseline"] = dict(Counter(outcomes.values()))
            else:
                config["results"].append(dict(id=v["id"], outcomes=dict(Counter(outcomes.values())),
                    paired=paired((outcomes[s], reference[s]) for s in reference)))
            write("run.json", config)
            print(f"{i}/{len(variants)} {v.get('category','baseline')} {v.get('incoming','')} / {v.get('outgoing','')}", flush=True)
    config["status"] = "finished"
    write("run.json", config)


if __name__ == "__main__":
    main()
