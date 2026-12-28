"""Check initial 2,000-game discoveries against the independent 3,000-game extension."""
import argparse
import csv
import json
from pathlib import Path
import tempfile
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from discover_packages import load, fit


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a = p.parse_args()
    manifest = json.loads((a.run / "run.json").read_text())
    if manifest["completed"] != 5000 or len(manifest["shards"]) != 2:
        p.error("Requires the 2000 + 3000 collection")
    sets = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, shard in enumerate(manifest["shards"]):
            path = Path(tmp) / str(i)
            path.mkdir()
            (path / shard).symlink_to((a.run / shard).resolve())
            (path / "run.json").write_text(json.dumps(dict(status="finished", shards=[shard])))
            sets.append(load(path))
    vec = DictVectorizer()
    x0 = vec.fit_transform(sets[0][0])
    x1 = vec.transform(sets[1][0])
    c0 = fit(x0, sets[0][1], sets[0][2])
    c1 = fit(x1, sets[1][1], sets[1][2])
    support0, support1 = sets[0][4], sets[1][4]
    rows = []
    for i, name in enumerate(vec.get_feature_names_out()):
        if not name.startswith("I:"):
            continue
        card, permanent = name[2:].split("\x1f")
        def counts(s):
            n = s[card, permanent, 0] + s[card, permanent, 1]
            total = s[card, None, 0] + s[card, None, 1]
            return n, total-n
        n0, a0 = counts(support0)
        n1, a1 = counts(support1)
        if min(n0,a0) < 20 or min(n1,a1) < 20:
            continue
        rows.append(dict(card=card, permanent=permanent, initial_n=n0, extension_n=n1,
                         initial_absent=a0, extension_absent=a1,
                         initial=float(c0[i]), extension=float(c1[i]),
                         same_sign=bool(c0[i]*c1[i] > 0)))
    rows.sort(key=lambda r: abs(r["initial"]), reverse=True)
    out = a.run / "analysis"
    with (out / "replication.csv").open("x", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=["card","permanent","initial_n","extension_n",
            "initial_absent","extension_absent","initial","extension","same_sign"])
        w.writeheader()
        w.writerows(rows)
    top = rows[:20]
    summary = dict(eligible=len(rows), same_sign=sum(r["same_sign"] for r in rows),
                   top20_same_sign=sum(r["same_sign"] for r in top), top20=top,
                   note="Independent extension; signs alone do not establish significance.")
    (out / "replication.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k:v for k,v in summary.items() if k != "top20"}))


if __name__ == "__main__":
    main()
