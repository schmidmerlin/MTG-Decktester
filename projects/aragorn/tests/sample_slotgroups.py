"""Sample one random 1-for-1 exploratory swap per Aragorn functional group."""
import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def sample(groups, main, pool, seed):
    rng = random.Random(seed)
    seen = [n for g in groups for n in g["testboard"]]
    if len(seen) != len(set(seen)) or set(seen) != set(pool):
        raise ValueError("Groups must partition the current testboard")
    pairs = []
    for group in groups:
        incoming, outgoing = group["testboard"], group["mainboard"]
        if not incoming or not outgoing or not set(outgoing) <= set(main):
            raise ValueError("Invalid group: " + group["name"])
        pairs.append(dict(group=group["name"], added=[rng.choice(incoming)],
                          removed=[rng.choice(outgoing)]))
    return pairs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    groups = json.loads((ROOT / "projects/aragorn/slotgroups_b4.json").read_text())["groups"]
    pool = [c["name"] for c in json.loads(
        (ROOT / "projects/aragorn/qualified_pool_b4.json").read_text())["cards"]]
    deck = (ROOT / "projects/aragorn/deck.txt").read_text().split("[Maindeck]")[1].split("[Testboard]")[0]
    main = [line[2:] for line in deck.splitlines() if line.startswith("1 ")]
    pairs = sample(groups, main, pool, a.seed)
    # The simulation runner accepts just removed/added fields.
    with a.out.open("x") as f:
        json.dump([{k: v for k, v in pair.items() if k != "group"} for pair in pairs], f, indent=2)
        f.write("\n")
    print(json.dumps(pairs, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
