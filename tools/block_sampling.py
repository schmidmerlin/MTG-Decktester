"""Adaptive multi-card exploration shared by deck adapters.

Only natural observation counts affect selection and block duration. Games in
one batch use the same list and can overshoot the mean draw threshold.
"""
import gzip
import json
import random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

from simulation_fingerprint import digest


def recommended_swaps(pool_size):
    if pool_size < 1:
        return 0
    if pool_size <= 5:
        return max(1, pool_size // 2)
    if pool_size <= 15:
        return 3
    if pool_size <= 30:
        return 5
    if pool_size <= 50:
        return 6
    if pool_size <= 75:
        return 8
    return 10


def select_variant(main, side, size, needs, rng, is_land, index):
    """Prefer undercovered candidates, then fill uniformly from the rest."""
    if len(set(main)) != len(main) or len(set(side)) != len(side) or set(main) & set(side):
        raise ValueError("Main and candidate pools must be unique and disjoint")
    if not 1 <= size <= min(len(main), len(side)):
        raise ValueError("Invalid swap size")
    priority = [n for n in side if n in needs]
    added = rng.sample(priority, min(size, len(priority)))
    added += rng.sample([n for n in side if n not in added], size - len(added))
    lands = [n for n in main if is_land(n)]
    nonlands = [n for n in main if not is_land(n)]
    q = sum(bool(is_land(n)) for n in added)
    if q > len(lands) or size - q > len(nonlands):
        raise ValueError("Selected candidates cannot preserve the land count")
    removed = rng.sample(lands, q) + rng.sample(nonlands, size - q)
    deck = sorted((set(main) - set(removed)) | set(added))
    return dict(id=index, added=added, removed=removed, deck_sha256=digest(deck))


def execute_blocks(out, main, side, size, is_land, task, workers, manifest,
                   seed, seed_start, threshold=2, batch=4, max_games=20000,
                   drawn_target=100, t4_target=40, land_protected=True, bracket="B4"):
    if not 1 <= workers <= 32 or not 1 <= batch <= 32 or not 1 <= threshold:
        raise ValueError("Invalid workers, batch or threshold")
    if max_games < 1 or seed_start < 0 or drawn_target < 1 or t4_target < 1:
        raise ValueError("Invalid budget, seed or coverage target")
    if bracket not in ("B3", "B4"):
        raise ValueError("Invalid bracket")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)
    counts = {n: Counter() for n in side}
    outcomes = Counter()
    variants, blocks = [], []
    total = 0
    land = is_land if land_protected else lambda _: False
    config = dict(manifest, status="running", sampling=dict(
        method="adaptive_mean_drawn_blocks", threshold=threshold, batch=batch,
        max_games=max_games, max_games_per_block=300, drawn_target=drawn_target,
        t4_target=t4_target, swaps=size, selection_seed=seed, seed_start=seed_start,
        land_protected=land_protected, workers=workers))

    def write(name, data):
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf8")

    def needs():
        return {n for n in side if counts[n]["drawn"] < drawn_target
                or counts[n]["t4"] < t4_target}

    def save():
        config.update(games_completed=total, outcomes=dict(outcomes),
                      observation_counts={n: dict(c) for n, c in counts.items()},
                      remaining=sorted(needs()), blocks=len(blocks),
                      mean_block_drawn=mean(b["mean_drawn"] for b in blocks) if blocks else None)
        write("selection.json", variants)
        write("blocks.json", blocks)
        write("run.json", config)

    save()
    try:
        with gzip.open(out / "games.jsonl.gz", "xt", encoding="utf8") as stream, Pool(workers) as pool:
            while needs() and total < max_games and not outcomes["error"]:
                v = select_variant(main, side, size, needs(), rng, land, len(variants))
                variants.append(v)
                draws = games = 0
                while draws < threshold * size and games < 300 and total < max_games:
                    n = min(batch, 300 - games, max_games - total)
                    jobs = [(bracket, v, seed_start + total + j) for j in range(n)]
                    for game in pool.imap(task, jobs, chunksize=1):
                        stream.write(json.dumps(game, ensure_ascii=False, separators=(",", ":")) + "\n")
                        total += 1
                        games += 1
                        outcome = game["outcome"]
                        outcomes[outcome] += 1
                        if outcome not in ("win", "loss", "draw"):
                            continue
                        for card in v["added"]:
                            access = game["access"].get(card)
                            if access and access["origin"] in ("opening", "normal", "extra"):
                                draws += 1
                                counts[card]["drawn"] += 1
                                if access["turn"] <= 4:
                                    counts[card]["t4"] += 1
                    if outcomes["error"]:
                        break
                blocks.append(dict(id=v["id"], games=games, mean_drawn=draws / size,
                                   cap_hit=games == 300 and draws < threshold * size))
                stream.flush()
                save()
        config["status"] = "finished" if not needs() and not outcomes["error"] else "incomplete"
    except BaseException:
        config["status"] = "interrupted"
        raise
    finally:
        save()
    return config
