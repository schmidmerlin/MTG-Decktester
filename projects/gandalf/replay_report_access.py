"""Recover access evidence for the exact recorded cohort; no new seeds."""
import argparse
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from .audit import HERE
from . import run_b3
from .pool_review import zones
from .run_pool import observations
from .throughput_loop_policy import LoopSafePilot


def access_events(events, names):
    sources={}
    for e in events:
        n=e.get("card")
        if n not in names or e["event"]!="access":continue
        kind=e.get("source_kind","natural" if e.get("source")=="opening" else "unknown")
        if kind not in ("natural","fetch","tutor","selection","bounce"):continue
        sources.setdefault(n,{})
        sources[n].setdefault(kind,dict(source=e.get("source",""),turn=e.get("own_turn")))
    return sources


def replay_file(args):
    source,dest,spec,path=args
    z=zones()
    card=spec["candidates"][int(path.name.split("-")[1].split(".")[0])]
    out=dest/path.name
    count=0
    with gzip.open(path,"rt") as inp,gzip.open(out,"wt") as f:
        for line in inp:
            row=json.loads(line)
            main=[n for n in spec["main"] if n!=row["cut"]]+[card]
            with patch.object(run_b3,"deck",return_value=dict(z,Maindeck=main)):
                g=run_b3.game(row["seed"],row["seat"],LoopSafePilot)
            names=set(main)|set(z["Commander"])
            seen=observations(g,names)
            if g["outcome"]!=row["outcome"] or any(sorted(seen[k])!=row[k] for k in seen):
                raise ValueError(f"Replay mismatch: {row['seed']}")
            row["sources"]=access_events(g["events"],names)
            f.write(json.dumps(row,separators=(",",":"))+"\n")
            count+=1
    return path.name,count


def replay_base(args):
    source,dest,spec=args
    z=dict(zones(),Maindeck=spec["main"])
    count=0
    with gzip.open(source/"baseline.jsonl.gz","rt") as inp,gzip.open(dest/"baseline.jsonl.gz","wt") as f,patch.object(run_b3,"deck",return_value=z):
        for line in inp:
            row=json.loads(line)
            g=run_b3.game(row["seed"],count%4,LoopSafePilot)
            names=set(z["Maindeck"])|set(z["Commander"])
            seen=observations(g,names)
            if g["outcome"]!=row["outcome"] or any(sorted(seen[k])!=row[k] for k in seen):
                raise ValueError(f"Baseline mismatch: {row['seed']}")
            row["sources"]=access_events(g["events"],names)
            f.write(json.dumps(row,separators=(",",":"))+"\n")
            count+=1
    return "baseline",count


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--dest",type=Path,required=True)
    p.add_argument("--execute",action="store_true")
    a=p.parse_args()
    spec=json.loads((a.source/"manifest.json").read_text())
    import hashlib
    for n,h in spec["source_sha256"].items():
        if hashlib.sha256((HERE/n).read_bytes()).hexdigest()!=h:
            raise ValueError("Original source changed: "+n)
    for n,k in (("fixed_swap_reference.json","reference_sha256"),("throughput_oracle.json","oracle_sha256")):
        if hashlib.sha256((HERE/n).read_bytes()).hexdigest()!=spec[k]:
            raise ValueError("Original data changed: "+n)
    paths=sorted(a.source.glob("candidate-*.jsonl.gz"))
    if not a.execute:
        print(json.dumps(dict(files=len(paths),new_seeds=0)))
        return
    a.dest.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(max_workers=6) as pool:
        jobs=[pool.submit(replay_file,(a.source,a.dest,spec,p)) for p in paths]
        jobs.append(pool.submit(replay_base,(a.source,a.dest,spec)))
        for job in as_completed(jobs):print(json.dumps(job.result()),flush=True)


if __name__=="__main__":main()
