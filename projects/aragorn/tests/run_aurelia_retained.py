"""Fresh category-matched exploration of the Aurelia Draw WR survivors."""
import argparse
import gzip
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from run_gc_all_slots import ROOT, adapter, check_pool, model_fingerprint, run_fingerprint, job, compact
from simulation_fingerprint import digest

SEED = 20261228
SEED_START = 2026190000
VALID = {"win", "loss", "draw"}
NATURAL = {"opening", "normal", "extra"}


def inputs():
    project = ROOT / "projects/aragorn"
    side = [c["name"] for c in json.loads((project / "qualified_pool_b4.json").read_text())["cards"]]
    groups = json.loads((project / "slotgroups_b4.json").read_text())["groups"]
    slots = {n: g["mainboard"] for g in groups for n in g["testboard"]}
    main = set(adapter.base.engine.original_main)
    assert len(side) == len(set(side)) and set(side) == set(slots) and not main & set(side)
    assert all(slots[n] and set(slots[n]) <= main for n in side)
    assert not any(adapter.base.is_land(n) for n in side)
    assert not any(adapter.base.is_land(o) for n in side for o in slots[n])
    return side, slots, main


def select(side, slots, main, needs, rng, index, seen):
    for _ in range(10000):
        priority = [n for n in side if n in needs]
        added = rng.sample(priority, min(4, len(priority)))
        added += rng.sample([n for n in side if n not in added], 4-len(added))
        removed = []
        for n in added:
            choices = [o for o in slots[n] if o not in removed]
            if not choices:
                break
            removed.append(rng.choice(choices))
        if len(removed) != len(added):
            continue
        key = tuple(sorted(added)), tuple(sorted(removed))
        if key in seen:
            continue
        seen.add(key)
        deck = main - set(removed) | set(added)
        assert len(deck) == 99
        return dict(id=index, added=added, removed=removed, deck_sha256=digest(sorted(deck)))
    raise RuntimeError("Could not find a new legal variant")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--max-games", type=int, default=40000)
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.workers <= 32 or a.max_games < 1:
        p.error("Invalid workers or budget")
    side, slots, main = inputs()
    if len(side) < 4:
        p.error("At least four candidates are required")
    validation = check_pool(ROOT, side, ["tools/card_rules_registry.json",
                                        "projects/aragorn/pilot_validation.json"])
    if not validation["ready"]:
        p.exit(2, json.dumps(validation, ensure_ascii=False, indent=2)+"\n")
    settings = dict(method="category_matched_random_swaps", swaps=4, drawn_target=1000,
                    t4_target=150, block_games=120, max_games=a.max_games,
                    seed=SEED, seed_start=SEED_START, pilot="accepted-expanded")
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    config = dict(schema=1, status="planned" if a.plan_only else "running", bracket="B4",
                  model=model, settings=settings, pool=side, validation=validation,
                  provenance="Fresh cohort; previous results are not pooled.",
                  sampling="Prioritise undercovered cards using natural access counts only.",
                  games_completed=0, outcomes={}, observation_counts={})
    a.out.mkdir(parents=True, exist_ok=False)
    variants, seen, counts, outcomes = [], set(), {n: Counter() for n in side}, Counter()
    rng = random.Random(SEED)

    def needs():
        return {n for n in side if counts[n]["drawn"] < 1000 or counts[n]["t4"] < 150}

    def save():
        config.update(observation_counts={n: dict(c) for n,c in counts.items()},
                      outcomes=dict(outcomes), remaining=sorted(needs()),
                      blocks=len(variants))
        for name, obj in [("run.json", config), ("selection.json", variants)]:
            (a.out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n")

    save()
    if a.plan_only:
        print("Planned", len(side), "cards; target 1000 Drawn / 150 T4")
        return
    try:
        with gzip.open(a.out / "games.jsonl.gz", "wt", encoding="utf8", compresslevel=5) as f, Pool(a.workers) as pool:
            while needs() and config["games_completed"] < a.max_games:
                v = select(side, slots, main, needs(), rng, len(variants), seen)
                variants.append(v)
                n = min(120, a.max_games-config["games_completed"])
                start = SEED_START + config["games_completed"]
                for r in pool.imap(job, ((v, start+j) for j in range(n)), chunksize=1):
                    f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
                    config["games_completed"] += 1
                    outcomes[r["outcome"]] += 1
                    if r["outcome"] == "error":
                        config.update(status="failed", error=r.get("error"))
                        raise RuntimeError(r.get("error"))
                    if r["outcome"] not in VALID:
                        continue
                    for card in v["added"]:
                        access = r["access"].get(card)
                        if access and access["origin"] in NATURAL:
                            counts[card]["drawn"] += 1
                            if access["turn"] <= 4:
                                counts[card]["t4"] += 1
                f.flush()
                save()
                print("Block", len(variants), "games", config["games_completed"],
                      "remaining", len(needs()), flush=True)
        config["status"] = "finished" if not needs() else "incomplete"
    except BaseException:
        config["status"] = "interrupted"
        raise
    finally:
        save()


if __name__ == "__main__":
    main()
