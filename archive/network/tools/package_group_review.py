"""Describe discovered groups' observed co-presence and negative cross-group links."""
import argparse
from collections import Counter
import csv
import gzip
import itertools
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "baseline_v06/engine"))
from package_events import cast_contexts


def main():
    p=argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a=p.parse_args()
    out=a.run/"analysis"
    manifest=json.loads((a.run/"run.json").read_text())
    groups=[tuple(r["cards"].split(" | ")) for r in csv.DictReader((out/"groups.csv").open())]
    edges={tuple(sorted((r["card_a"],r["card_b"]))):float(r["weight"])
           for r in csv.DictReader((out/"network.csv").open())}
    counts=Counter()
    for shard in manifest["shards"]:
        with gzip.open(a.run/shard,"rt") as f:
            for line in f:
                row=json.loads(line)
                if row["outcome"] not in ("win","loss","draw"):
                    continue
                hits=set()
                for e,board in cast_contexts(row["events"]):
                    context=board|{e["card"]}
                    for i,g in enumerate(groups):
                        if i not in hits and set(g)<=context:
                            hits.add(i)
                for i in hits:
                    counts[i,"n"]+=1
                    counts[i,"w"]+=row["outcome"]=="win"
    with (out/"group_support.csv").open("x",newline="") as f:
        w=csv.writer(f);w.writerow(["cards","score","context_games","wins","wr"])
        original=list(csv.DictReader((out/"groups.csv").open()))
        for i,g in enumerate(groups):
            n=counts[i,"n"];wins=counts[i,"w"]
            w.writerow([" | ".join(g),original[i]["score"],n,wins,wins/n if n else ""])
    cross=[]
    for a1,b1 in itertools.combinations(groups,2):
        if set(a1)&set(b1):
            continue
        vals=[edges[tuple(sorted((x,y)))] for x in a1 for y in b1 if tuple(sorted((x,y))) in edges]
        if len(vals)>=3 and sum(v<0 for v in vals)>=3:
            cross.append(dict(group_a=" | ".join(a1),group_b=" | ".join(b1),
                              known_links=len(vals),negative_links=sum(v<0 for v in vals),
                              mean_weight=sum(vals)/len(vals)))
    cross.sort(key=lambda r:r["mean_weight"])
    with (out/"group_conflicts.csv").open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["group_a","group_b","known_links","negative_links","mean_weight"])
        w.writeheader();w.writerows(cross)
    print(json.dumps(dict(groups=len(groups),groups_with_20_context_games=sum(counts[i,"n"]>=20
                         for i in range(len(groups))),cross_group_candidates=len(cross))))


if __name__=="__main__":
    main()
