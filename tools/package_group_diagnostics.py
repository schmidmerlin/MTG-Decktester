"""Exploratory three-card contrasts and cast-turn sensitivity on stored B4 games."""
import argparse
from collections import defaultdict
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"baseline_v06/engine"))
sys.path.insert(0,str(ROOT/"projects/aragorn/tests"))
from package_events import cast_contexts
import run_package_discovery as adapter
from package_diagnostics import feature

def read(run):
    land=adapter.adapter.base.is_land
    manifest=json.loads((run/"run.json").read_text())
    rows=[]
    for part,shard in enumerate(manifest["shards"]):
        with gzip.open(run/shard,"rt") as f:
            for line in f:
                r=json.loads(line)
                if r["outcome"] not in ("win","loss","draw"):continue
                first={}
                for e,b in cast_contexts(r["events"]):
                    first.setdefault(e["card"],(e,b))
                for a,(e,b) in first.items():
                    if land(a):continue
                    x=feature(e,b)
                    x={k:v for k,v in x.items() if not k.startswith(("B:","I:"))}
                    rows.append((r["game_id"],part,a,frozenset(n for n in b if n!=a and not land(n)),
                                 int(r["outcome"]=="win"),e["turn"],x,1/math.sqrt(len(first))))
    return rows

def predictions(rows):
    v=DictVectorizer()
    x=v.fit_transform(r[6] for r in rows)
    y=np.array([r[4] for r in rows]);w=np.array([r[7] for r in rows])
    part=np.array([r[1] for r in rows])
    fold=np.array([int.from_bytes(hashlib.sha256(str(r[0]).encode()).digest()[:2],"big")%5 for r in rows])
    def predict(train,test):
        m=LogisticRegression(C=1,solver="liblinear",max_iter=300,random_state=19)
        m.fit(x[train],y[train],sample_weight=w[train])
        return m.predict_proba(x[test])[:,1]
    # Each game's prediction is out of fold for the full-sample exploration.
    full=np.zeros(len(rows));initial=np.zeros(len(rows))
    for k in range(5):
        test=fold==k
        full[test]=predict(~test,test)
        tr=(part==0)&(fold!=k);te=(part==0)&(fold==k)
        initial[te]=predict(tr,te)
    initial[part==1]=predict(part==0,part==1)
    return full,initial

def zero():return [0,0,0.,0.]
def add(d,k,y,res):
    v=d[k];v[0]+=1;v[1]+=y;v[2]+=res;v[3]+=res*res

def subtract(*vs):
    return [vs[0][i]-sum(v[i] for v in vs[1:]) for i in range(4)]

def calc(cells):
    if min(c[0] for c in cells)<2:return None
    # cells are 00, 10, 01, 11, with B and C present at A's first cast.
    means=[c[2]/c[0] for c in cells]
    effect=means[3]-means[1]-means[2]+means[0]
    se=math.sqrt(sum(max(0,(c[3]-c[2]**2/c[0])/(c[0]-1))/c[0] for c in cells))
    return dict(cells=[dict(n=c[0],wins=c[1]) for c in cells],
                residual_contrast=effect,se=se,z=effect/se if se else 0)

def analyse(rows,probs,cutoff):
    totals=defaultdict(zero);single=defaultdict(zero);joint=defaultdict(zero)
    for r,p in zip(rows,probs):
        gid,part,a,b,y,turn,_,_=r
        if cutoff and turn>cutoff:continue
        res=y-float(p)
        # part 2 pools all observations.
        for s in (part,2):
            add(totals,(s,a),y,res)
            for n in b:add(single,(s,a,n),y,res)
            for n,m in itertools.combinations(sorted(b),2):add(joint,(s,a,n,m),y,res)
    def cells(s,a,b,c):
        t=totals[s,a];u=single[s,a,b];v=single[s,a,c];j=joint.get((s,a,b,c),zero())
        return [subtract(t,u,v,[-x for x in j]),subtract(u,j),subtract(v,j),j]
    results=[]
    for (s,a,b,c) in joint:
        if s!=2:continue
        allc=cells(2,a,b,c)
        if min(v[0] for v in allc)<25:continue
        full=calc(allc)
        c0=cells(0,a,b,c);c1=cells(1,a,b,c)
        d=calc(c0) if min(v[0] for v in c0)>=15 else None
        v=calc(c1) if min(v[0] for v in c1)>=15 else None
        results.append(dict(cast=a,board=[b,c],full=full,discovery=d,extension=v))
    fullrank=sorted(results,key=lambda r:abs(r["full"]["z"]),reverse=True)
    discover=sorted((r for r in results if r["discovery"]),
                    key=lambda r:abs(r["discovery"]["z"]),reverse=True)
    top=discover[:20]
    matched=[r for r in top if r["extension"]]
    same=sum(r["discovery"]["residual_contrast"]*r["extension"]["residual_contrast"]>0 for r in matched)
    return dict(candidates=len(results),discovery_eligible=len(discover),
                top20_with_extension=len(matched),top20_same_sign=same,
                top_full=fullrank[:30],top_discovery=top)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    a=p.parse_args()
    rows=read(a.run)
    full,split=predictions(rows)
    results={}
    for cutoff in (0,10):
        results["all" if not cutoff else "through_turn_10"]=dict(
            full=analyse(rows,full,cutoff),independent=analyse(rows,split,cutoff))
    out=a.run/"analysis"/"triple_diagnostics.json"
    with out.open("x") as f:json.dump(results,f,indent=2)
    for key,v in results.items():
        print(key,{k:v["independent"][k] for k in
                   ("candidates","discovery_eligible","top20_with_extension","top20_same_sign")})
        for r in v["independent"]["top_discovery"][:5]:
            print(r["cast"],r["board"],"discovery",round(r["discovery"]["residual_contrast"]*100,1),
                  "extension",round(r["extension"]["residual_contrast"]*100,1) if r["extension"] else None)

if __name__=="__main__":main()
