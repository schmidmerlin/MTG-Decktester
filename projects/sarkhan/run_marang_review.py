"""Paired B3 diagnosis of Marang River Regent, with bounded samples."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .pilot import game
from .testboard_pilot import TestboardPilot
from .run_swaps import make_deck, record

CARD = "Marang River Regent"

class LegacyMarang(TestboardPilot):
    marang_corrected = False

def run(out, n):
    out.mkdir(parents=True, exist_ok=True)
    deck = make_deck(CARD, "Shadowspear")
    for label, cls in [("legacy", LegacyMarang), ("corrected", TestboardPilot)]:
        counts = {k:Counter() for k in set(deck)|{"Sarkhan, Soul Aflame"}}
        outcomes, wins = Counter(), []
        rows, examples = [], []
        for i in range(n):
            result = game(2300000+i, i%4, pilot_class=cls, deck=deck)
            record(result, deck, counts, outcomes, wins)
            events = result["events"]
            accesses = [e for e in events if e.get("card")==CARD and e.get("event")=="access"
                        and e.get("source_kind") in ("natural","fetch")]
            casts = [e for e in events if e.get("card")==CARD and e.get("event")=="cast"]
            modes = Counter("omen" if e.get("source_kind")=="omen" else "dragon" for e in casts)
            extra = [e for e in events if e.get("event","").startswith("marang_")]
            row = dict(seed=2300000+i, seat=i%4, outcome=result["outcome"],
                       round=result["round"], drawn=bool(accesses),
                       t4=any(e.get("own_turn",999)<=4 for e in accesses),
                       played=bool(casts), modes=dict(modes),
                       cast_turns=[e.get("own_turn") for e in casts],
                       diagnostics=extra)
            rows.append(row)
            if casts and len(examples)<4:
                idx = next(j for j,e in enumerate(events) if e.get("card")==CARD and e.get("event")=="cast")
                examples.append(dict(seed=2300000+i, outcome=result["outcome"],
                                     events=events[max(0,idx-3):idx+10]))
            if result["outcome"] not in ("win","loss","draw"):
                print("Nonvalid", label, i, result["outcome"], flush=True)
        (out/(label+".json")).write_text(json.dumps(dict(counts=counts,outcomes=outcomes,rows=rows),
                                                   ensure_ascii=False,separators=(",",":"))+"\n")
        (out/(label+"-examples.json")).write_text(json.dumps(examples,ensure_ascii=False,indent=2)+"\n")
        print(label,dict(outcomes),dict(counts[CARD]),flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--n",type=int,default=150)
    a=ap.parse_args()
    if not 1<=a.n<=300:
        raise SystemExit("N must be between 1 and 300")
    run(a.out,a.n)
