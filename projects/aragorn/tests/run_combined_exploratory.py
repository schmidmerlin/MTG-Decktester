"""Full-pool exploratory swaps, conditional on unchanged land-capable count.

Planning does not execute games. Simulation requires every pool card to be
implemented in the pilot. No Game Changer count limits apply to this setup.
"""
import argparse
import gzip
import hashlib
import json
import math
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import run_gc_swap as gc
from compact_randomswap import compact

import combined_card_rules
combined_card_rules.install()
import combined_extended_rules
from aragorn_policy import choose, expanded_priority
combined_extended_rules.install(choose, expanded_priority)

engine = gc.engine
ROOT = Path(__file__).resolve().parents[3]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def is_land(name):
    # A land on either face counts for this experiment. New GC lands must
    # still gain actual mana/land rules in the pilot before running games.
    return engine.common.landopt(name) or (
        name in gc.cards and "Land" in gc.cards[name]["type_line"].split(" — ")[0]
    )


def pool_names():
    return list(dict.fromkeys([*engine.board, *gc.candidates]))


def pending_cards():
    return sorted(n for n in pool_names()
                  if n in gc.cards and gc.cards[n]["eligible"]
                  and not gc.cards[n]["pilot_ready"])


def sample_variants(main, pool, k, count, seed, land_pred=is_land):
    """Uniform over all k-out/k-in subset pairs with equal land counts."""
    if len(set(main)) != len(main) or len(set(pool)) != len(pool) or set(main) & set(pool):
        raise ValueError("Deck and pool must be singleton and disjoint")
    if k < 1 or k > min(len(main), len(pool)) or count < 1:
        raise ValueError("Invalid swap size or variant count")
    ml = [n for n in main if land_pred(n)]
    mn = [n for n in main if not land_pred(n)]
    pl = [n for n in pool if land_pred(n)]
    pn = [n for n in pool if not land_pred(n)]
    choices = []
    for q in range(k + 1):
        if q <= min(len(ml), len(pl)) and k-q <= min(len(mn), len(pn)):
            weight = math.comb(len(ml), q)*math.comb(len(pl), q)*math.comb(len(mn), k-q)*math.comb(len(pn), k-q)
            choices.append((q, weight))
    if not choices:
        raise ValueError("No swaps preserve the land count")
    rng = random.Random(seed)
    for i in range(count):
        ticket = rng.randrange(sum(w for _, w in choices))
        for q, w in choices:
            if ticket < w:
                break
            ticket -= w
        removed = rng.sample(ml, q) + rng.sample(mn, k-q)
        added = rng.sample(pl, q) + rng.sample(pn, k-q)
        deck = sorted((set(main)-set(removed)) | set(added))
        yield dict(id=i, removed=removed, added=added, deck_sha256=digest(deck))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--variants", type=int, default=120)
    p.add_argument("--swaps", type=int, default=8)
    p.add_argument("--games", type=int, default=40)
    p.add_argument("--seed", type=int, default=20261227)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--plan-only", action="store_true")
    a = p.parse_args()
    if not 1 <= a.games <= 300 or not 1 <= a.workers <= 32:
        p.error("games must be 1–300 and workers 1–32")
    if not 1 <= a.variants <= 1000 or not 1 <= a.swaps <= 8:
        p.error("variants must be 1–1000 and swaps 1–8 for this pool")
    pool = pool_names()
    variants = list(sample_variants(engine.original_main, pool, a.swaps, a.variants, a.seed))
    pending = pending_cards()
    if not a.plan_only:
        import sys
        sys.path.insert(0,str(ROOT/'tools'))
        from pool_readiness import check_pool
        validation=check_pool(ROOT,pool,["tools/card_rules_registry.json",
                                        "projects/aragorn/pilot_validation.json"])
        if not validation['ready']:
            p.exit(2, "Pool validation failed:\n"+json.dumps(validation,indent=2)+"\n")
        pending=[]
    a.out.mkdir(parents=True, exist_ok=False)
    write_json(a.out/"selection.json", variants)
    write_json(a.out/"run.json", dict(
        status="plan_only" if a.plan_only else "running", bracket="B4",
        method="uniform subset pairs conditional on equal land-capable count",
        gc_limits=False, land_count=sum(map(is_land, engine.original_main)),
        pool=pool, pool_sha256=digest(pool), main_sha256=digest(sorted(engine.original_main)),
        swaps=a.swaps, variants=a.variants, games_per_variant=a.games,
        selection_seed=a.seed, game_seed_index_start=12000,
        unimplemented=pending, games_completed=0,
        opponent_model="established B4 weighted pod and seat schedule"))
    if a.plan_only:
        print("Plan only; no games played. Unimplemented:", len(pending))
        return
    jobs = (( "B4", v, 12000 + v["id"]*a.games + j)
            for v in variants for j in range(a.games))
    counts = Counter()
    with gzip.open(a.out/"games.jsonl.gz", "wt", encoding="utf8") as f, Pool(a.workers) as workers:
        for r in workers.imap(engine.task, jobs, chunksize=1):
            counts[r["outcome"]] += 1
            f.write(json.dumps(compact(r), ensure_ascii=False, separators=(",", ":"))+"\n")
    config = json.loads((a.out/"run.json").read_text())
    config.update(status="finished", games_completed=sum(counts.values()), outcomes=dict(counts))
    write_json(a.out/"run.json", config)
    print(dict(counts))
    if counts["error"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
