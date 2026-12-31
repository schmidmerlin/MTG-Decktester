"""Independently verify the saved exploration against its block definitions."""
import argparse
import csv
import json
import gzip
from collections import Counter
from pathlib import Path
from .pool_review import zones, legal_deck
from .run_pool import candidates


def verify(path):
    path = Path(path)
    manifest = json.loads((path / "manifest.json").read_text())
    z = zones()
    main, commander, side = z["Maindeck"], z["Commander"], candidates()
    blocks = {b["id"]: b for b in manifest["blocks"]}
    counts = {n: {k: [0, 0] for k in ("drawn", "played", "t4", "overall")}
              for n in commander + main + side}
    outcomes, sizes = Counter(), Counter()
    for b in blocks.values():
        deck = [n for n in main if n not in b["removed"]] + b["added"]
        assert legal_deck(deck), b["id"]
        assert len(b["added"]) == len(b["removed"]) == 10
    raw = path / "games.jsonl"
    stream = raw.open() if raw.exists() else gzip.open(path / "games.jsonl.gz", "rt")
    with stream as f:
        for i, line in enumerate(f):
            g = json.loads(line)
            assert g["seed"] == manifest["seed"] + i and g["seat"] == i % 4
            b = blocks[g["block"]]
            present = (set(main)-set(b["removed"])) | set(b["added"]) | set(commander)
            assert all(set(g[k]) <= present for k in ("drawn", "played", "t4"))
            assert set(g["t4"]) <= set(g["drawn"])
            outcome = g["outcome"]
            outcomes[outcome] += 1
            sizes[g["block"]] += 1
            if outcome == "limit":
                continue
            for n in present:
                counts[n]["overall"][0] += 1
                counts[n]["overall"][1] += outcome == "win"
            for k in ("drawn", "played", "t4"):
                for n in g[k]:
                    counts[n][k][0] += 1
                    counts[n][k][1] += outcome == "win"
    assert dict(outcomes) == manifest["outcomes"]
    assert sum(outcomes.values()) == manifest["games"] <= manifest["budget"]
    assert all(sizes[i] == b["games"] <= 300 for i,b in blocks.items())
    with (path / "cards.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert {r["card"] for r in rows} == set(counts)
    for r in rows:
        for k, (n, wins) in counts[r["card"]].items():
            assert (int(r[k+"_n"]), int(r[k+"_wins"])) == (n, wins), (r["card"], k)
            assert (abs(float(r[k+"_wr"])-100*wins/n) < 1e-8 if n else r[k+"_wr"] == "")
    return dict(games=sum(outcomes.values()), cards=len(rows), blocks=len(blocks),
                outcomes=dict(outcomes), verified=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    print(json.dumps(verify(p.parse_args().path), indent=2))
