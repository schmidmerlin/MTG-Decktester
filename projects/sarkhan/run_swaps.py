"""Bounded B3 testboard screen and finalist confirmation."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .audit import HERE
from .pilot import game
from .testboard_pilot import TestboardPilot, EXTRA

OUTS = ["Shadowspear", "Mystic Remora", "Kindred Discovery"]
METRICS = ("drawn", "played", "t4", "tutored", "overall")

def baseline():
    return [n for line in (HERE/"baseline.txt").read_text().splitlines() if line.strip()
            for k,n in [line.split(" ",1)] for _ in range(int(k))][:-1]

def make_deck(incoming=None, outgoing=None):
    deck = baseline()
    if incoming:
        if incoming in deck or outgoing not in deck:
            raise ValueError("Invalid swap")
        deck[deck.index(outgoing)] = incoming
    return deck

def record(result, deck, counts, outcomes, wins):
    outcome = result["outcome"]
    outcomes[outcome] += 1
    wins.append(1 if outcome == "win" else 0 if outcome in ("loss","draw") else None)
    if outcome not in ("win","loss","draw"):
        return
    seen = {m:set() for m in METRICS}
    seen["overall"] = set(deck) | {"Sarkhan, Soul Aflame"}
    allowed = seen["overall"]
    for e in result["events"]:
        n, kind = e.get("card"), e.get("event")
        if n not in allowed:
            continue
        if kind == "access" and e.get("source_kind") in ("natural","fetch"):
            seen["drawn"].add(n)
            if e.get("own_turn",999) <= 4:
                seen["t4"].add(n)
        if kind in ("cast","land","tutor_board"):
            seen["played"].add(n)
        if kind == "tutor_draw":
            seen["tutored"].add(n)
            counts[n]["tutor_events"] += 1
    for m, names in seen.items():
        for n in names:
            counts[n][m+"_n"] += 1
            counts[n][m+"_wins"] += outcome == "win"

def run_arm(dest, label, incoming, outgoing, seed, n):
    path = dest/(label+".json")
    deck = make_deck(incoming, outgoing)
    config = dict(incoming=incoming, outgoing=outgoing, seed=seed, n=n,
                  bracket="B3", deck=deck)
    if path.exists():
        saved=json.loads(path.read_text())
        if saved["config"] != config:
            raise ValueError("Conflicting checkpoint "+str(path))
        counts={k:Counter(v) for k,v in saved["counts"].items()}
        outcomes=Counter(saved["outcomes"])
        wins=saved["wins"]
    else:
        counts={k:Counter() for k in set(deck)|{"Sarkhan, Soul Aflame"}}
        outcomes=Counter()
        wins=[]
    def save():
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(config=config, counts=counts, outcomes=outcomes, wins=wins),
                                  separators=(",",":"), sort_keys=True)+"\n")
        tmp.replace(path)
    for i in range(len(wins),n):
        try:
            result=game(seed+i,i%4,pilot_class=TestboardPilot,deck=deck)
            record(result,deck,counts,outcomes,wins)
        except Exception as exc:
            outcomes["technical_abort"] += 1
            save()
            raise RuntimeError(f"{label} seed {seed+i}: {exc}") from exc
        if (i+1)%10 == 0:
            save()
    save()
    return json.loads(path.read_text())

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    args=ap.parse_args()
    dest=args.out
    dest.mkdir(parents=True,exist_ok=True)
    import subprocess,sys
    subprocess.run([sys.executable,"-m","unittest","discover","-s","projects/sarkhan/tests","-q"],check=True)
    from .preflight import check
    if not check()["ready"]:
        raise SystemExit("Baseline preflight failed")
    if any(n not in baseline() for n in OUTS):
        raise SystemExit("Historical OUT shortlist no longer matches the current baseline")
    cards=list(EXTRA)
    if len(cards)!=24 or len(cards)*len(OUTS)*40+40+3*180+180 != 3640:
        raise SystemExit("Unexpected budget")
    ref=run_arm(dest,"reference_screen",None,None,1500000,40)
    arms=[]
    for i,c in enumerate(cards):
        for j,o in enumerate(OUTS):
            a=run_arm(dest,f"screen_{i:02}_{j}",c,o,1500000,40)
            arms.append(a)
        print(f"Screen {i+1}/{len(cards)} {c}",flush=True)
    def drawn(a,c):
        d=a["counts"][c]
        return d.get("drawn_wins",0)/max(1,d.get("drawn_n",0))
    # Screen candidates by pooled Drawn WR. Break ties using paired deck wins.
    def score(c):
        group=[a for a in arms if a["config"]["incoming"]==c]
        w=sum(a["counts"][c].get("drawn_wins",0) for a in group)
        n=sum(a["counts"][c].get("drawn_n",0) for a in group)
        return (w/max(1,n),sum(sum(v==1 for v in a["wins"]) for a in group))
    finalists=sorted(cards,key=score,reverse=True)[:3]
    selection=[]
    for c in finalists:
        options=[a for a in arms if a["config"]["incoming"]==c]
        best=max(options,key=lambda a:(drawn(a,c),sum(v==1 for v in a["wins"])))
        selection.append((c,best["config"]["outgoing"]))
    (dest/"selection.json").write_text(json.dumps(selection,indent=2,ensure_ascii=False)+"\n")
    run_arm(dest,"reference_final",None,None,1500040,180)
    for i,(c,o) in enumerate(selection):
        run_arm(dest,f"final_{i}",c,o,1500040,180)
        print(f"Final {i+1}/3 {c}",flush=True)
    print("Completed 3640 planned games",flush=True)

if __name__ == "__main__":
    main()
