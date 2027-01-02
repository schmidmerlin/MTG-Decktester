"""Adaptive, land-protected Sarkhan B3 exploration. Never selects by wins."""
import argparse
import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path
from .audit import HERE
from .pilot import game
from .testboard_pilot import TestboardPilot, EXTRA, CURRENT
from .run_swaps import baseline, record, METRICS
from . import mana
from .report import RAMP

BUDGET=4800
SWAPS=5
SEED=20270102
TARGET_DRAWN=100
TARGET_T4=40
RAMP_NAMES=RAMP|{"Sarkhan, Fireblood","Lapis Orb of Dragonkind"}

def oracle():
    return json.loads((HERE/"oracle.json").read_text())|EXTRA|CURRENT

def is_land(n, data):
    return n in mana.MODAL or "Land" in data[n]["type_line"].split(" // ")[0].split()

def composition(deck,data):
    return dict(lands=sum(is_land(n,data) for n in deck),
                ramp=sum(n in RAMP_NAMES for n in deck),
                creatures=sum("Creature" in data[n]["type_line"].split(" // ")[0].split() for n in deck))

def save(path,state):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state,ensure_ascii=False,separators=(",",":"))+"\n")
    tmp.replace(path)

def choose(r, incoming, counts, eligible):
    # Sampling weights depend exclusively on observed access counts.
    missing=[n for n in incoming if counts[n].get("drawn_n",0)<TARGET_DRAWN
             or counts[n].get("t4_n",0)<TARGET_T4]
    chosen=[]
    while missing and len(chosen)<SWAPS:
        weights=[max((TARGET_DRAWN-counts[n].get("drawn_n",0))/TARGET_DRAWN,
                     (TARGET_T4-counts[n].get("t4_n",0))/TARGET_T4, .01) for n in missing]
        n=r.choices(missing,weights=weights,k=1)[0]
        chosen.append(n);missing.remove(n)
    chosen+=r.sample([n for n in incoming if n not in chosen],SWAPS-len(chosen))
    return chosen,r.sample(eligible,SWAPS)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    subprocess.run([sys.executable,"-m","unittest","discover","-s","projects/sarkhan/tests","-q"],check=True)
    from .preflight import check
    if not check()["ready"]:
        raise SystemExit("Baseline preflight failed")
    data=oracle(); mainboard=baseline()
    incoming=(HERE/"testboard.txt").read_text().splitlines()
    protected=set(json.loads((HERE/"protected_exploration.json").read_text()))
    eligible=[n for n in mainboard if not is_land(n,data) and n not in protected]
    if (len(eligible)<SWAPS or len(incoming)<SWAPS or len(set(incoming))!=len(incoming)
            or any(n in mainboard for n in incoming)):
        raise SystemExit("Invalid pool")
    if any(data[n]["legalities"]["commander"]!="legal" or set(data[n]["color_identity"])-set("UR") for n in incoming):
        raise SystemExit("Illegal testboard")
    args.out.mkdir(parents=True,exist_ok=True)
    path=args.out/"state.json"
    config=dict(budget=BUDGET,swaps=SWAPS,selection_seed=SEED,game_seed_start=2000000,
                baseline=mainboard,incoming=incoming,protected=sorted(protected),
                eligible=eligible,targets=dict(drawn=TARGET_DRAWN,t4=TARGET_T4),
                block_mean_drawn=2,land_protected=True,bracket="B3")
    if path.exists():
        state=json.loads(path.read_text())
        if state["config"]!=config:
            raise SystemExit("Checkpoint configuration mismatch")
        if state.get("pending"):
            state["outcomes"]["technical_abort"]=state["outcomes"].get("technical_abort",0)+1
            state["pending"]=False
    else:
        state=dict(config=config,counts={n:{} for n in set(mainboard)|set(incoming)|{"Sarkhan, Soul Aflame"}},
                   outcomes={},blocks=[],attempts=0,pending=False)
    counts={n:Counter(v) for n,v in state["counts"].items()}
    outcomes=Counter(state["outcomes"])
    def checkpoint():
        state["counts"]=counts;state["outcomes"]=outcomes;save(path,state)
    def complete():
        return all(counts[n]["drawn_n"]>=TARGET_DRAWN and counts[n]["t4_n"]>=TARGET_T4 for n in incoming)
    while state["attempts"]<BUDGET and not complete():
        block=state["blocks"][-1] if state["blocks"] and not state["blocks"][-1]["closed"] else None
        if block is None:
            r=random.Random(f"{SEED}:block:{len(state['blocks'])}")
            ins,outs=choose(r,incoming,counts,eligible)
            deck=[n for n in mainboard if n not in outs]+ins
            assert len(deck)==99 and len(set(ins))==SWAPS and not set(ins)&set(outs)
            digest=hashlib.sha256(json.dumps(deck,ensure_ascii=False).encode()).hexdigest()
            block=dict(incoming=ins,outgoing=outs,deck_hash=digest,composition=composition(deck,data),
                       access={n:0 for n in ins},outcomes={},wins=[],closed=False)
            state["blocks"].append(block);checkpoint()
        deck=[n for n in mainboard if n not in block["outgoing"]]+block["incoming"]
        seed=2000000+state["attempts"]
        seat=state["attempts"]%4
        state["attempts"]+=1;state["pending"]=True;checkpoint()
        try:
            g=game(seed,seat,pilot_class=TestboardPilot,deck=deck)
        except Exception as exc:
            outcomes["technical_abort"]+=1
            state["pending"]=False
            block.setdefault("errors",[]).append(dict(seed=seed,error=repr(exc)))
            checkpoint()
            raise RuntimeError(f"Technical abort at {seed}: {exc}") from exc
        record(g,deck,counts,outcomes,block["wins"])
        bo=Counter(block["outcomes"]);bo[g["outcome"]]+=1;block["outcomes"]=bo
        if g["outcome"] in ("win","loss","draw"):
            accessed={e.get("card") for e in g["events"]
                      if e["event"]=="access" and e.get("source_kind") in ("natural","fetch")}
            for n in block["incoming"]:
                block["access"][n]+=n in accessed
        if sum(block["access"].values())>=2*SWAPS or len(block["wins"])>=300:
            block["closed"]=True
        state["pending"]=False;checkpoint()
        if state["attempts"]%200==0:
            print("Attempts",state["attempts"],"blocks",len(state["blocks"]),
                  "covered",sum(counts[n]["drawn_n"]>=TARGET_DRAWN and counts[n]["t4_n"]>=TARGET_T4 for n in incoming),flush=True)
    if state["blocks"]:
        state["blocks"][-1]["closed"]=True
    state["complete_coverage"]=complete()
    checkpoint()
    print("Finished",state["attempts"],"attempts; complete coverage",complete(),flush=True)

if __name__=="__main__":
    main()
