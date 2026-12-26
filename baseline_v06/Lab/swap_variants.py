"""Generate reproducible exploratory or explicitly constrained Lab variants."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path


def expand(groups):
    slots = {}
    for group in groups:
        count = group.get("count", 1)
        if not isinstance(count, int) or count < 1:
            raise ValueError("Invalid count")
        for i in range(1, count + 1):
            key = group["name"] + "#" + str(i)
            if key in slots:
                raise ValueError("Duplicate group: " + key)
            slots[key] = {k: v for k, v in group.items() if k != "count"}
    return slots


def compact(slots):
    groups = {}
    for spec in slots.values():
        name = spec["name"]
        if name in groups:
            if {k:v for k,v in groups[name].items() if k != "count"} != spec:
                raise ValueError("Conflicting card definition")
            groups[name]["count"] += 1
        else:
            groups[name] = dict(spec, count=1)
    return list(groups.values())


def cap(size):
    if size <= 5: return min(size, 2)
    if size <= 15: return 3
    if size <= 30: return 5
    if size <= 50: return 6
    if size <= 75: return 8
    return 10


def variant(deck, board, seed, k=None, out_tags=None, in_tags=None, tags=None):
    main = expand(deck["cards"])
    side = expand(board)
    if set(main) & set(side):
        raise ValueError("Slots overlap between main and sideboard")
    tags = tags or {}
    outs = [n for n in main if out_tags is None or tags.get(n) in out_tags]
    ins = [n for n in side if in_tags is None or tags.get(n) in in_tags]
    limit = min(cap(len(side)), len(outs), len(ins))
    k = limit if k is None else k
    if not 1 <= k <= limit:
        raise ValueError("Swap count exceeds available slots or start limit")
    rng = random.Random(seed)
    removed, added = rng.sample(outs, k), rng.sample(ins, k)
    for key in removed: del main[key]
    for key in added: main[key] = side[key]
    return dict(commander=deck["commander"], cards=compact(main)), dict(
        seed=seed, removed=removed, added=added, swaps=k)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deck", required=True, type=Path)
    p.add_argument("--board", required=True, type=Path, help="JSON list of card groups")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--swaps", type=int)
    p.add_argument("--tags", type=Path, help="JSON mapping slot names to effective tags")
    p.add_argument("--out-tags", nargs="+")
    p.add_argument("--in-tags", nargs="+")
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    if (a.out_tags or a.in_tags) and not a.tags:
        p.error("Tag restrictions require --tags")
    read = lambda path: json.loads(path.read_text(encoding="utf8"))
    deck, log = variant(read(a.deck), read(a.board), a.seed, a.swaps,
                        a.out_tags, a.in_tags, read(a.tags) if a.tags else None)
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out/"deck.json").write_text(json.dumps(deck, indent=2), encoding="utf8")
    (a.out/"selection.json").write_text(json.dumps(log, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
