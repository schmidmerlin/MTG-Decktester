"""Common Aragorn entry point. Plans by default. Use --execute to play games.

The adapter reuses the existing combined pilot and swap executor. It supports
the registered expanded pool and the current qualified subset of that pool.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from simulation_fingerprint import digest, model_fingerprint, run_fingerprint
from simulation_runner import execute


def build_plan(mode, main, pool, games, variants, swaps, seed, land_pred, sample):
    if not 1 <= games <= 300 or not 1 <= variants <= 1000:
        raise ValueError("games must be 1–300 and variants 1–1000")
    if len(main) != len(set(main)) or len(pool) != len(set(pool)) or set(main) & set(pool):
        raise ValueError("Main and candidate pool must be unique and disjoint")
    if mode == "contrast":
        return [dict(id=-1, removed=[], added=[])]
    if mode == "explore":
        return list(sample(main, pool, swaps, variants, seed, land_pred))
    raise ValueError("Unsupported mode")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("explore", "contrast", "swaps"), required=True)
    parser.add_argument("--bracket", choices=("B3", "B4", "both"), required=True)
    parser.add_argument("--pool", type=Path, help="Versioned JSON with a cards array")
    parser.add_argument("--swaps-file", type=Path,
                        help="JSON array of objects with one removed and one added card")
    parser.add_argument("--sampling", choices=("block", "fixed"), default="block",
                        help="Exploration sampling method (default adaptive block)")
    parser.add_argument("--threshold", type=int, default=2, help="Mean natural draws per block card")
    parser.add_argument("--batch", type=int, default=4, help="Games per stopping check")
    parser.add_argument("--max-games", type=int, default=20000, help="Adaptive exploration budget")
    parser.add_argument("--games", type=int, default=40, help="Games per variant per bracket")
    parser.add_argument("--variants", type=int, default=1)
    parser.add_argument("--swaps", type=int, help="Cards per side (default from pool size)")
    parser.add_argument("--seed", type=int, default=20261227, help="Selection seed")
    parser.add_argument("--seed-start", type=int, required=True, help="First game index")
    parser.add_argument("--land-protected", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.mode in ("explore", "swaps") and not args.pool:
        parser.error("explore and swaps require an explicit --pool")
    if (args.mode == "swaps") != bool(args.swaps_file):
        parser.error("--swaps-file is required only for swaps")
    if args.mode == "contrast" and args.bracket != "both":
        parser.error("contrast requires --bracket both")
    if args.mode == "contrast" and args.pool:
        parser.error("contrast uses the unchanged deck; omit --pool")
    if args.seed_start < 0 or not 1 <= args.workers <= 32:
        parser.error("seed-start must be nonnegative and workers 1–32")
    if args.execute and not args.out:
        parser.error("--execute requires --out")
    adaptive = args.mode == "explore" and args.sampling == "block"
    if adaptive and (args.bracket == "both" or args.threshold < 1 or not 1 <= args.batch <= 32 or args.max_games < 1):
        parser.error("block exploration requires one bracket, positive threshold and budget, batch 1–32")
    # Install the same existing pilot for both brackets before validation.
    import run_accepted_exploratory as adapter
    main_deck = list(adapter.base.engine.original_main)
    pool = []
    if args.pool:
        pool = [c["name"] for c in json.loads(args.pool.read_text(encoding="utf8"))["cards"]]
        if len(pool) != len(set(pool)) or set(pool) & set(main_deck):
            parser.error("selected pool must be unique and disjoint from the main deck")
        if not set(pool) <= set(adapter.names):
            parser.error("selected pool contains cards outside the implemented adapter pool")
    from block_sampling import recommended_swaps
    if args.swaps is None:
        args.swaps = recommended_swaps(len(pool)) if pool else 8
    try:
        if args.mode == "explore" and not args.land_protected:
            # Existing sampler preserves land count. Free swaps use the
            # existing uniform sampler with a constant land predicate.
            land = lambda n: False
        else:
            land = adapter.base.is_land
        if args.mode == "swaps":
            pairs = json.loads(args.swaps_file.read_text(encoding="utf8"))
            if not isinstance(pairs, list) or not pairs:
                raise ValueError("swaps-file must contain a nonempty list")
            plan = [dict(id=-1, removed=[], added=[])]
            seen = set()
            for i, pair in enumerate(pairs):
                removed, added = pair["removed"], pair["added"]
                if len(removed) != 1 or len(added) != 1 or removed[0] not in main_deck or added[0] not in pool:
                    raise ValueError("Each swap must remove one main card and add one pool card")
                if args.land_protected and land(removed[0]) != land(added[0]):
                    raise ValueError("Swap changes the land count")
                key = (removed[0], added[0])
                if key in seen:
                    raise ValueError("Duplicate swap")
                seen.add(key)
                plan.append(dict(id=i, removed=removed, added=added))
            if not 1 <= args.games <= 300 or len(pairs) > 1000:
                raise ValueError("Invalid game or swap count")
        elif adaptive:
            if not 1 <= args.swaps <= min(len(main_deck), len(pool)):
                raise ValueError("Invalid adaptive swap size")
            plan = []
        else:
            plan = build_plan(args.mode, main_deck, pool, args.games, args.variants,
                              args.swaps, args.seed, land, adapter.base.sample_variants)
    except ValueError as exc:
        parser.error(str(exc))
    brackets = ["B3", "B4"] if args.bracket == "both" else [args.bracket]
    settings = dict(pilot="accepted-expanded", opponent="existing weighted profiles",
                    stopping="existing adapter limits", metrics="existing draw tracking v1")
    models = {b: model_fingerprint(ROOT, "aragorn", "projects/aragorn/aragorn_policy.py", b, settings)
              for b in brackets}
    selection = dict(mode=args.mode, pool=pool, variants=plan, land_protected=args.land_protected)
    if adaptive:
        selection = dict(mode="explore", method="adaptive_mean_drawn_blocks", pool=pool,
                         land_protected=args.land_protected, swaps=args.swaps, threshold=args.threshold,
                         batch=args.batch, max_games=args.max_games, drawn_target=100, t4_target=40)
    # Each variant gets a distinct game-index range. The same index is used
    # in both brackets, preserving the adapter's seat and seed schedule.
    schedule = dict(start=args.seed_start, games=args.games, selection_seed=args.seed,
                    mapping=("start + offset (matched)" if args.mode == "swaps"
                             else "start + variant_position * games + offset"))
    if adaptive:
        schedule = dict(start=args.seed_start, selection_seed=args.seed, mapping="start + completed games")
        stopping = dict(max_games=args.max_games, max_games_per_block=300, threshold=args.threshold,
                        batch=args.batch, drawn_target=100, t4_target=40)
    else:
        stopping = dict(games_per_variant=args.games, technical_limits="adapter")
    manifest = dict(schema=1, models=models, selection=selection, seed_schedule=schedule,
                    stopping=stopping, run_sha256={b: run_fingerprint(models[b]["model_sha256"],
                    selection, schedule, stopping) for b in brackets})
    if not args.execute:
        print(json.dumps({k:v for k,v in manifest.items() if k != "models"}, ensure_ascii=False, indent=2))
        print("Plan only. No games played.")
        return
    from pool_readiness import check_pool
    if pool:
        validation = check_pool(ROOT, pool, ["tools/card_rules_registry.json",
                                             "projects/aragorn/pilot_validation.json"])
        if not validation["ready"]:
            parser.error("pool validation failed: " + json.dumps(validation))
    manifest["validation"] = "candidate pool checked" if pool else "unchanged legacy deck"
    if adaptive:
        from block_sampling import execute_blocks
        cfg = execute_blocks(args.out, main_deck, pool, args.swaps, adapter.base.is_land,
                             adapter.base.engine.task, args.workers, manifest, args.seed, args.seed_start,
                             threshold=args.threshold, batch=args.batch, max_games=args.max_games,
                             land_protected=args.land_protected, bracket=args.bracket)
        print({k: cfg[k] for k in ("status", "games_completed", "outcomes", "blocks", "remaining")})
        if cfg["status"] != "finished":
            raise SystemExit(1)
        return
    jobs = ((b, v, args.seed_start + (0 if args.mode == "swaps" else pos * args.games) + j)
            for pos, v in enumerate(plan) for j in range(args.games) for b in brackets)
    counts = execute(args.out, jobs, adapter.base.engine.task, args.workers, manifest)
    print(counts)
    if counts.get("error"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
