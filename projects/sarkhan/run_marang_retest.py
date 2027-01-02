"""Fresh, bounded B3 retest of the Marang-for-Shadowspear variant."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from .pilot import game
from .preflight import check
from .run_swaps import make_deck, record
from .testboard_pilot import TestboardPilot

CARD = "Marang River Regent"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    if not check()["ready"]:
        raise SystemExit("Preflight failed")
    subprocess.run([sys.executable,"-m","unittest","discover","-s","projects/sarkhan/tests","-q"],check=True)
    args.out.mkdir(parents=True,exist_ok=False)
    deck=make_deck(CARD,"Shadowspear")
    counts={k:Counter() for k in set(deck)|{"Sarkhan, Soul Aflame"}}
    outcomes,wins,rows=Counter(),[],[]
    for i in range(300):
        seed=2400000+i
        try:
            result=game(seed,i%4,pilot_class=TestboardPilot,deck=deck)
            record(result,deck,counts,outcomes,wins)
            events=result["events"]
            casts=[e for e in events if e.get("event")=="cast" and e.get("card")==CARD]
            rows.append(dict(seed=seed,seat=i%4,outcome=result["outcome"],round=result["round"],
                modes=dict(Counter("omen" if e.get("source_kind")=="omen" else "dragon" for e in casts)),
                diagnostics=[e for e in events if e.get("event","").startswith("marang_")]))
        except Exception as exc:
            (args.out/"abort.json").write_text(json.dumps(dict(seed=seed,error=repr(exc),completed=len(rows))))
            raise
    result=dict(config=dict(bracket="B3",seed=2400000,n=300,seat="i mod 4",deck=deck,
        commander="Sarkhan, Soul Aflame",pilot="TestboardPilot",outgoing="Shadowspear",incoming=CARD),
        counts=counts,outcomes=outcomes,rows=rows)
    (args.out/"run.json").write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n")
    print(json.dumps(dict(outcomes=outcomes,card=counts[CARD])))
if __name__=="__main__":
    main()
