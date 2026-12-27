"""Paired, one-for-one Game Changer screening for the Aragorn B4 pilot."""
import argparse
import gzip
import json
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from simulation_fingerprint import model_fingerprint, run_fingerprint
from pool_readiness import check_pool
import run_accepted_exploratory as adapter


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, default=20261229)
    p.add_argument("--seed-start", type=int, required=True)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--pair-target", type=int, default=100)
    p.add_argument("--max-variant-games", type=int, default=20000)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    if not 1 <= a.workers <= 32 or not 1 <= a.pair_target <= 300 or a.seed_start < 0 or a.max_variant_games < 1:
        p.error("Invalid budget, seed or worker count")

    overlay = json.loads((ROOT / "projects/aragorn/slotgroups_b4.json").read_text())["overlays"]
    group = next(g for g in overlay if g["name"] == "Game Changer")
    gc = {c["name"]: c for c in json.loads((ROOT / "projects/aragorn/gc_pool.json").read_text())["cards"]
          if c["eligible"]}
    main_deck = list(adapter.base.engine.original_main)
    pool = [c["name"] for c in json.loads((ROOT / "projects/aragorn/qualified_pool_b4.json").read_text())["cards"]]
    incoming, outgoing = group["testboard"], group["mainboard"]
    if (set(incoming) != set(pool) & set(gc) or set(outgoing) != set(main_deck) & set(gc)
            or len(set(incoming)) != len(incoming) or len(set(outgoing)) != len(outgoing)):
        p.error("Game Changer overlay does not match the current eligible pool")
    fast = sum(bool(gc[n]["permanent_fast_mana"]) for n in outgoing)
    if len(outgoing) > 6 or fast > 3:
        p.error("Baseline exceeds the B4 Game Changer limits")
    pairs = []
    for n in incoming:
        for m in outgoing:
            next_fast = fast + int(bool(gc[n]["permanent_fast_mana"])) - int(bool(gc[m]["permanent_fast_mana"]))
            if next_fast > 3:
                p.error("A pair exceeds the B4 Permanent Fast Mana limit")
            pairs.append(dict(id=len(pairs), added=[n], removed=[m],
                              outgoing_land=bool(adapter.base.is_land(m)),
                              incoming_land=bool(adapter.base.is_land(n)),
                              fast_mana_after=next_fast))
    settings = dict(pilot="accepted-expanded", method="game_changer_paired_screen",
                    pair_target=a.pair_target, drawn_target=100, t4_target=40,
                    max_pair_games=300, max_variant_games=a.max_variant_games,
                    land_policy="all Game Changers eligible; land count may change",
                    seed=a.seed, seed_start=a.seed_start)
    model = model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", "B4", settings)
    selection = dict(mode="game_changer_screen", pairs=pairs)
    manifest = dict(schema=1, model=model, selection=selection, settings=settings,
                    run_sha256=run_fingerprint(model["model_sha256"], selection,
                        dict(start=a.seed_start, mapping="start + pair_id * 300 + offset"), settings))
    if not a.execute:
        print(json.dumps(dict(incoming=len(incoming), outgoing=len(outgoing), pairs=len(pairs),
                              minimum_variant_games=len(pairs)*a.pair_target, settings=settings), indent=2))
        return
    ready = check_pool(ROOT, incoming, ["tools/card_rules_registry.json",
                                       "projects/aragorn/pilot_validation.json"])
    if not ready["ready"]:
        p.error("Pool validation failed: " + json.dumps(ready))
    a.out.mkdir(parents=True, exist_ok=False)
    rng = random.Random(a.seed)
    stats = [Counter() for _ in pairs]
    coverage = {n: Counter() for n in incoming}
    outcomes = Counter()
    total = 0
    status = "running"

    def save():
        write(a.out / "selection.json", pairs)
        write(a.out / "run.json", dict(manifest, status=status, variant_games=total,
              outcomes=dict(outcomes), coverage={n: dict(c) for n,c in coverage.items()},
              pair_stats=[dict(c) for c in stats]))

    save()
    try:
        with gzip.open(a.out / "games.jsonl.gz", "xt", encoding="utf8") as stream, Pool(a.workers) as workers:
            while total < a.max_variant_games and not outcomes["error"]:
                pending = [i for i,c in enumerate(stats) if c["paired"] < a.pair_target and c["attempts"] < 300]
                if not pending:
                    pending = [i for i,c in enumerate(stats) if c["attempts"] < 300 and
                               (coverage[pairs[i]["added"][0]]["drawn"] < 100 or
                                coverage[pairs[i]["added"][0]]["t4"] < 40)]
                if not pending:
                    break
                least = min(stats[i]["attempts"] for i in pending)
                i = rng.choice([j for j in pending if stats[j]["attempts"] == least])
                pair, st = pairs[i], stats[i]
                n = min(40, 300-st["attempts"], a.max_variant_games-total)
                if st["paired"] < a.pair_target:
                    n = min(n, a.pair_target-st["paired"])
                start = a.seed_start + i*300 + st["attempts"]
                jobs = []
                for j in range(n):
                    jobs.extend([("B4", dict(id=-1, removed=[], added=[]), start+j),
                                 ("B4", pair, start+j)])
                results = workers.imap(adapter.base.engine.task, jobs, chunksize=1)
                for baseline in results:
                    variant = next(results)
                    for game in (baseline, variant):
                        stream.write(json.dumps(game, ensure_ascii=False, separators=(",", ":")) + "\n")
                        outcomes[("baseline_" if game["variant"] == -1 else "swap_") + game["outcome"]] += 1
                        if game["outcome"] == "error":
                            outcomes["error"] += 1
                    st["attempts"] += 1
                    total += 1
                    valid = ("win", "loss", "draw")
                    if variant["outcome"] in valid:
                        st["valid"] += 1
                        st["wins"] += variant["outcome"] == "win"
                        acc = variant.get("access", {}).get(pair["added"][0])
                        if acc and acc["origin"] in ("opening", "normal", "extra"):
                            c = coverage[pair["added"][0]]
                            c["drawn"] += 1
                            c["t4"] += acc["turn"] <= 4
                    if baseline["outcome"] in valid and variant["outcome"] in valid:
                        st["paired"] += 1
                        st["baseline_wins"] += baseline["outcome"] == "win"
                        st["paired_wins"] += variant["outcome"] == "win"
                        st["swap_only"] += variant["outcome"] == "win" and baseline["outcome"] != "win"
                        st["baseline_only"] += baseline["outcome"] == "win" and variant["outcome"] != "win"
                stream.flush()
                save()
                if total % 2000 < n:
                    print("Variant games", total, flush=True)
        complete = (all(c["paired"] >= a.pair_target for c in stats) and
                    all(c["drawn"] >= 100 and c["t4"] >= 40 for c in coverage.values()))
        status = "finished" if complete and not outcomes["error"] else "incomplete"
    except BaseException:
        status = "interrupted"
        raise
    finally:
        save()
    print(dict(status=status, variant_games=total, outcomes=dict(outcomes),
               coverage={n:dict(c) for n,c in coverage.items()}), flush=True)
    if status != "finished":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
