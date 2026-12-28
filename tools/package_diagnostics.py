"""Post-hoc diagnostics on existing package shards. Never runs simulations."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"baseline_v06/engine"))
from package_events import cast_contexts

PAIRS=[
    ("Jetmir, Nexus of Revels","Aragorn, the Uniter"),
    ("Overwhelming Stampede","Fyndhorn Elves"),
    ("Intruder Alarm","Selvala, Heart of the Wilds"),
    ("Archivist of Oghma","Kinnan, Bonder Prodigy"),
    ("Aragorn, the Uniter","Jetmir, Nexus of Revels"),
    ("Beast Whisperer","Chulane, Teller of Tales"),
    ("Bloom Tender","Intruder Alarm"),
]
GROUPS=[
    ("Archivist of Oghma","Kinnan, Bonder Prodigy","Llanowar Elves"),
    ("Archivist of Oghma","Inga and Esika","Kinnan, Bonder Prodigy"),
    ("Archivist of Oghma","Intruder Alarm","Kinnan, Bonder Prodigy"),
    ("Arcane Denial","Jetmir, Nexus of Revels","Noble Hierarch"),
]
CARDS=["Overwhelming Stampede","Jetmir, Nexus of Revels","Beast Whisperer",
       "Eladamri's Call","Green Sun's Zenith","Recruiter of the Guard"]


def feature(e, board):
    card=e["card"]
    cre=min(e["creatures"]/3,5)
    power=min(e["power"]/10,8)
    turn=min(e["turn"]/5,5)
    seq=min(e["number"]/10,8)
    x={"A:"+card:1,"creatures":cre,"power":power,"turn":turn,"spells":seq,
       "lands":e["lands"]/4,"Acre:"+card:cre,"Apow:"+card:power,"Aturn:"+card:turn}
    for other in board:
        if other!=card:
            x["B:"+other]=1
            x["I:"+card+"\x1f"+other]=1
    return x


def load(run):
    manifest=json.loads((run/"run.json").read_text())
    rows=[]; labels=[]; ids=[]; parts=[]
    pair=defaultdict(Counter); groups=defaultdict(Counter); bands=defaultdict(Counter)
    wanted={a for a,b in PAIRS}
    for part,shard in enumerate(manifest["shards"]):
        with gzip.open(run/shard,"rt",encoding="utf8") as f:
            for line in f:
                r=json.loads(line)
                if r["outcome"] not in ("win","loss","draw"):continue
                win=int(r["outcome"]=="win")
                first={}
                group_hit=set()
                for e,board in cast_contexts(r["events"]):
                    card=e["card"]
                    first.setdefault(card,(e,board))
                    context=board|{card}
                    for g in GROUPS:
                        if set(g)<=context:group_hit.add(g)
                for g in group_hit:
                    groups[g,part]["n"]+=1;groups[g,part]["w"]+=win
                for card,(e,board) in first.items():
                    rows.append(feature(e,board));labels.append(win);ids.append(r["game_id"]);parts.append(part)
                    if card in CARDS:
                        band="0-2" if e["creatures"]<=2 else "3-5" if e["creatures"]<=5 else "6+"
                        bands[card,band]["n"]+=1;bands[card,band]["w"]+=win
                    if card in wanted:
                        for a,b in PAIRS:
                            if a!=card:continue
                            state="present" if b in board else "absent"
                            pair[a,b,part,state]["n"]+=1;pair[a,b,part,state]["w"]+=win
    return rows,np.array(labels),np.array(ids),np.array(parts),pair,groups,bands


def table(counter):
    return [dict(key=list(k) if isinstance(k,tuple) else k,**v,
                 wr=v["w"]/v["n"] if v["n"] else None)
            for k,v in counter.items()]


def predictive(rows,y,ids,parts):
    train=parts==0; test=parts==1
    vec=DictVectorizer()
    x=vec.fit_transform(r for r,t in zip(rows,train) if t)
    z=vec.transform(r for r,t in zip(rows,test) if t)
    names=vec.get_feature_names_out()
    train_ids=ids[train]; test_ids=ids[test]
    def weights(g):
        c=Counter(g.tolist())
        return np.array([1/math.sqrt(c[int(i)]) for i in g])
    w=weights(train_ids)
    out={}; losses={}
    masks={
      "cast_context":np.array([n.startswith(("A:","Aturn:")) or n in ("turn","spells") for n in names]),
      "general_board":np.array([not n.startswith(("B:","I:")) for n in names]),
      "board_identities":np.array([not n.startswith("I:") for n in names]),
      "specific_interactions":np.ones(len(names),dtype=bool)}
    unique,inverse=np.unique(test_ids,return_inverse=True)
    for label,mask in masks.items():
        m=LogisticRegression(C=1,solver="liblinear",max_iter=300,random_state=19)
        m.fit(x[:,mask],y[train],sample_weight=w)
        p=np.clip(m.predict_proba(z[:,mask])[:,1],1e-9,1-1e-9)
        ll=-(y[test]*np.log(p)+(1-y[test])*np.log1p(-p))
        bs=(p-y[test])**2
        n=np.bincount(inverse)
        game_ll=np.bincount(inverse,weights=ll)/n
        game_bs=np.bincount(inverse,weights=bs)/n
        losses[label]=game_ll
        out[label]=dict(log_loss=float(game_ll.mean()),brier=float(game_bs.mean()),
                        games=len(unique),features=int(mask.sum()))
    rng=np.random.default_rng(20261228)
    comparisons={}
    for a,b in [("cast_context","general_board"),("general_board","board_identities"),
                ("board_identities","specific_interactions")]:
        diff=losses[a]-losses[b]
        boot=np.array([rng.choice(diff,len(diff),replace=True).mean() for _ in range(1000)])
        comparisons[a+" -> "+b]=dict(improvement=float(diff.mean()),
               bootstrap_95=[float(v) for v in np.quantile(boot,[.025,.975])])
    return dict(models=out,comparisons=comparisons,
                note="Train on first 2000, evaluate on additional 3000. Game-average losses. "
                     "Bootstrap conditional on fitted models; post-hoc diagnostic.")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    a=p.parse_args()
    rows,y,ids,parts,pairs,groups,bands=load(a.run)
    result=dict(pairs=table(pairs),groups=table(groups),creature_bands=table(bands),
                predictive=predictive(rows,y,ids,parts))
    out=a.run/"analysis"/"diagnostics.json"
    with out.open("x",encoding="utf8") as f:json.dump(result,f,indent=2)
    print(json.dumps(result["predictive"],indent=2))


if __name__=="__main__":
    main()
