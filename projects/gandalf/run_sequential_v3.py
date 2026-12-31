"""Five user-selected sequential swaps, B3 N300, fresh combined validation."""
import argparse
import csv
import gzip
import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
from . import run_b3
from .alpha_pilot import AlphaPilot
from .audit import HERE
from .pool_review import legal_deck, zones
from .run_confirmed_v2 import base
from .run_pool import observations

PAIRS=[("Expropriate","Talisman of Creativity"),
       ("Intuition","Urza's Ruinous Blast"),
       ("Inspired Ultimatum","Talisman of Progress"),
       ("Sakashima the Impostor","Ral, Monsoon Mage"),
       ("Expressive Iteration","Gogo, Master of Mimicry")]
N=300
SEED=31000000
VALIDATION_SEED=32000000
ROCKS={"Arcane Signet","Talisman of Creativity","Talisman of Progress",
       "Sol Ring","Relic of Legends","Fellwar Stone"}

def chunk(args):
    main,start,end,seed=args
    z=dict(zones(),Maindeck=main)
    rows=[]
    with patch.object(run_b3,"deck",return_value=z):
        for i in range(start,end):
            g=run_b3.game(seed+i,i%4,AlphaPilot)
            events=g["events"]
            seen=observations(g,set(main)|{"Gandalf, Party Guest"})
            early=[e for e in events if e.get("own_turn",999)<=4]
            lands={e["card"] for e in early if e["event"]=="land" and "card" in e}
            rocks={e["card"] for e in early if e["event"]=="cast" and e.get("card") in ROCKS}
            gandalf=any(e["event"]=="cast" and e.get("card")=="Gandalf, Party Guest" for e in early)
            rows.append(dict(seed=seed+i,seat=i%4,outcome=g["outcome"],
                             round=g["round"],lands_t4=len(lands),rocks_t4=len(rocks),
                             gandalf_cast_t4=gandalf,**{k:sorted(v) for k,v in seen.items()}))
    return rows

def paired(a,b):
    valid={"win","loss","draw"}
    pairs=[(x,y) for x,y in zip(a,b) if x["outcome"] in valid and y["outcome"] in valid]
    assert all(x["seed"]==y["seed"] and x["seat"]==y["seat"] for x,y in pairs)
    d=[int(y["outcome"]=="win")-int(x["outcome"]=="win") for x,y in pairs]
    n=len(d); mean=sum(d)/n if n else 0
    se=math.sqrt(sum((v-mean)**2 for v in d)/(n-1)/n) if n>1 else 0
    return dict(n=n,delta_pp=100*mean,lo_pp=100*(mean-1.96*se),
                hi_pp=100*(mean+1.96*se),gained=d.count(1),lost=d.count(-1))

def run_arm(pool,out,label,main,seed):
    assert legal_deck(main)
    jobs=[(main,i,min(i+60,N),seed) for i in range(0,N,60)]
    rows=[r for batch in pool.map(chunk,jobs) for r in batch]
    with gzip.open(out/(label+".jsonl.gz"),"wt") as f:
        for r in rows:f.write(json.dumps(r,separators=(",",":"))+"\n")
    valid=[r for r in rows if r["outcome"] in ("win","loss","draw")]
    counts=Counter(r["outcome"] for r in rows)
    cards={}
    for r in valid:
        for metric in ("drawn","played","t4"):
            for c in r[metric]:
                v=cards.setdefault(c,{k:[0,0] for k in ("drawn","played","t4")})[metric]
                v[0]+=1;v[1]+=r["outcome"]=="win"
    with (out/(label+"-cards.csv")).open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["card"]+[k+"_"+v for k in ("drawn","played","t4") for v in ("n","wins","wr")])
        for c in main+["Gandalf, Party Guest"]:
            m=cards.get(c,{k:[0,0] for k in ("drawn","played","t4")})
            w.writerow([c]+[x for k in ("drawn","played","t4") for x in
                         (m[k][0],m[k][1],100*m[k][1]/m[k][0] if m[k][0] else "")])
    n=len(valid)
    summary=dict(outcomes=dict(counts),valid=n,wr=100*counts["win"]/n if n else None,
        lands_t4=sum(r["lands_t4"] for r in valid)/n if n else None,
        rocks_t4=sum(r["rocks_t4"] for r in valid)/n if n else None,
        gandalf_cast_t4_pct=100*sum(r["gandalf_cast_t4"] for r in valid)/n if n else None)
    return rows,summary

def run(out):
    original=base()
    for inc,cut in PAIRS:
        assert cut in original and inc not in original
        assert legal_deck([inc if x==cut else x for x in original])
    out.mkdir(parents=True,exist_ok=False)
    report=dict(bracket="B3",n=N,budget=2400,seed=SEED,validation_seed=VALIDATION_SEED,
       games=0,reference=original,proposed=PAIRS,steps=[],
       rule="Accept if paired delta >= 2 pp and approximate 95% CI lower bound > 0; otherwise retain reference. Limits excluded from paired comparisons.",
       status="running")
    def save(): (out/"manifest.json").write_text(json.dumps(report,indent=2)+"\n")
    save()
    with ProcessPoolExecutor(max_workers=5) as pool:
        current=original
        prev,summary=run_arm(pool,out,"baseline",current,SEED)
        report["baseline_metrics"]=summary;report["games"]+=N;save()
        for i,(inc,cut) in enumerate(PAIRS,1):
            trial=[inc if n==cut else n for n in current]
            rows,metrics=run_arm(pool,out,"step-%02d"%i,trial,SEED)
            delta=paired(prev,rows)
            accept=delta["delta_pp"]>=2 and delta["lo_pp"]>0
            record=dict(incoming=inc,outgoing=cut,accepted=accept,comparison=delta,metrics=metrics)
            report["steps"].append(record);report["games"]+=N
            if accept: current,prev=trial,rows
            save()
            print(json.dumps(record),flush=True)
        report["provisional_deck"]=current
        if current!=original:
            a,ma=run_arm(pool,out,"validation-base",original,VALIDATION_SEED)
            b,mb=run_arm(pool,out,"validation-combination",current,VALIDATION_SEED)
            report["games"]+=2*N
            report["validation"]=dict(comparison=paired(a,b),baseline=ma,combination=mb)
        else:
            report["validation"]="No accepted changes; identical to original, validation skipped."
    report["status"]="complete";save()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE/"results/sequential-v3-b3-n300")
    p.add_argument("--execute",action="store_true")
    a=p.parse_args()
    if a.execute:run(a.out)
    else:print(json.dumps(dict(bracket="B3",n=N,pairs=PAIRS,max_games=2400),indent=2))
