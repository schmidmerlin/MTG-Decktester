"""Generate coverage-balanced random variants with a saved selection manifest."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path
from swap_variants import expand, compact, cap


def batch(deck, board, variants, seed, swaps=None, out_tags=None, in_tags=None, tags=None):
    main, side = expand(deck["cards"]), expand(board)
    if set(main) & set(side):
        raise ValueError("Overlapping slots")
    tags = tags or {}
    outs = [n for n in main if out_tags is None or tags.get(n) in out_tags]
    ins = [n for n in side if in_tags is None or tags.get(n) in in_tags]
    limit = min(cap(len(side)), len(outs), len(ins))
    k = limit if swaps is None else swaps
    if variants < 1 or not 1 <= k <= limit:
        raise ValueError("Invalid variant count or swap count")
    rng = random.Random(seed)
    usage_out, usage_in = Counter(), Counter()
    def select(pool, usage):
        # Random tie breaking keeps coverage balanced across the batch.
        return sorted(pool, key=lambda n: (usage[n], rng.random()))[:k]
    for index in range(variants):
        removed, added = select(outs, usage_out), select(ins, usage_in)
        current = main.copy()
        for n in removed: del current[n]
        for n in added: current[n] = side[n]
        usage_out.update(removed)
        usage_in.update(added)
        yield (dict(commander=deck["commander"], cards=compact(current)),
               dict(index=index, removed=removed, added=added, swaps=k, seed=seed,
                    design="coverage_balanced_random"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deck", required=True, type=Path)
    p.add_argument("--board", required=True, type=Path)
    p.add_argument("--variants", type=int, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--swaps", type=int)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    read = lambda path: json.loads(path.read_text(encoding="utf8"))
    a.out.mkdir(parents=True, exist_ok=False)
    manifest = []
    for deck, log in batch(read(a.deck), read(a.board), a.variants, a.seed, a.swaps):
        folder = a.out / f"variant_{log['index']:04d}"
        folder.mkdir()
        (folder/"deck.json").write_text(json.dumps(deck, indent=2), encoding="utf8")
        manifest.append(log)
    (a.out/"selection.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
