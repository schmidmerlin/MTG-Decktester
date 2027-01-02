"""Paired B3 policy comparison. No deck changes."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .pilot import game
from .testboard_pilot import TestboardPilot
from .preflight import check
from .remora_test import CommanderFirstRemora

def summarize(g):
    events = g["events"]
    casts = [e for e in events if e["event"] == "cast" and e.get("card") == "Mystic Remora"]
    draws = [e for e in events if e["event"] == "access" and e.get("source") == "Mystic Remora"]
    upkeeps = [e for e in events if e["event"] == "remora_upkeep"]
    return {"seed": g["seed"], "seat": g["seat"], "outcome": g["outcome"],
            "cast_turns": [e["own_turn"] for e in casts],
            "draw_turns": [e["own_turn"] for e in draws],
            "upkeep": [{"turn": e["own_turn"], "age": e["age"], "paid": e["paid"]} for e in upkeeps],
            "commander_turns": [e["own_turn"] for e in events if e["event"] == "cast" and e.get("card") == "Sarkhan, Soul Aflame"]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    args=p.parse_args()
    if not check()["ready"]:
        raise SystemExit("Baseline preflight failed")
    dest=Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    for label, cls in [("current", TestboardPilot), ("commander_first", CommanderFirstRemora)]:
        path = dest/(label+".jsonl")
        done = sum(1 for _ in path.open()) if path.exists() else 0
        with path.open("a") as f:
            for i in range(done, 300):
                row=summarize(game(1300000+i, i%4, pilot_class=cls))
                f.write(json.dumps(row)+"\n")
        print(label, flush=True)

if __name__ == "__main__":
    main()
