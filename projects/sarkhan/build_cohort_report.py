"""Adapt Sarkhan game events to the shared single-bracket report shell."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from .report import aggregate


def build(raw, dest, pilot_commit, seed):
    dest.mkdir(parents=True, exist_ok=True)
    with raw.open() as f:
        rows, outcomes = aggregate(json.loads(line) for line in f if line.strip())
    categories = {"Land": "Land", "Mana/Ramp": "Mana/Ramp",
                  "Interaktion/Schutz": "Interaction/Protection",
                  "Kreaturen": "Creature", "Utility": "Utility", "Commander": "Commander"}
    for row in rows:
        row.update(bracket="B3", origin="Main", category=categories[row["category"]])
    with (dest / "cards.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sources = defaultdict(lambda: [0, 0])
    with raw.open() as f:
        for line in f:
            game = json.loads(line)
            if game["outcome"] not in {"win", "loss", "draw"}:
                continue
            seen = set()
            for event in game["events"]:
                if event["event"] == "access" and event.get("source_kind") in {"natural", "fetch"}:
                    key = (event.get("card"), event["source_kind"], event.get("source", ""))
                elif event["event"] == "tutor_draw":
                    key = (event.get("card"), "Tutor Draw", event.get("tutor", ""))
                else:
                    continue
                if key[0] and key not in seen:
                    seen.add(key)
                    sources[key][0] += 1
                    sources[key][1] += game["outcome"] == "win"
    with (dest / "sources.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bracket", "card", "origin", "source", "n", "wins", "wr"])
        w.writeheader()
        for (card, origin, source), (n, wins) in sorted(sources.items()):
            w.writerow(dict(bracket="B3", card=card, origin=origin, source=source,
                            n=n, wins=wins, wr=100*wins/n))
    valid = sum(outcomes.get(k, 0) for k in ("win", "loss", "draw"))
    summary = dict(metric_schema="tutor-draw-separate-board-played-v2",
                   report_title="Sarkhan · B3 N500 · Pilot v3",
                   description="Aktualisierter Pilot. 500 Versuche, Limits ausgeschlossen.",
                   outcomes={"B3 " + k: v for k, v in outcomes.items()},
                   valid=valid, win_rate=100*outcomes["win"]/valid,
                   technical_limits={"technical_aborts_final": 0, "round_limits": outcomes.get("limit", 0)})
    (dest / "selection.json").write_text(json.dumps(
        {"design": "fixed baseline", "variants": 1, "bracket": "B3", "swaps": []}, indent=2)+"\n")
    with (dest / "composition.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bracket", "metric", "count", "n", "wr"])
        w.writeheader()
        for metric, count in (("Deck size", sum(int(r["copies"]) for r in rows)),
                              ("Regular lands", sum(int(r["copies"]) for r in rows if r["category"] == "Land"))):
            w.writerow(dict(bracket="B3", metric=metric, count=count, n=valid,
                            wr=100*outcomes["win"]/valid))
    z = 1.959963984540054
    rate = outcomes["win"] / valid
    center = (rate + z*z/(2*valid)) / (1 + z*z/valid)
    margin = z*math.sqrt(rate*(1-rate)/valid + z*z/(4*valid*valid)) / (1 + z*z/valid)
    summary["wilson_95"] = [100*(center-margin), 100*(center+margin)]
    (dest / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n")
    run = dict(deck="Sarkhan, Soul Aflame", bracket="B3", run_id=dest.parent.name,
               attempts=sum(outcomes.values()), valid=valid, seed_start=seed,
               seed_end=seed+sum(outcomes.values())-1, seat="index modulo 4",
               pilot_code_commit=pilot_commit, opponents="Lab B3 calibrated, balanced pod schedule",
               metric_definition=summary["metric_schema"], outcomes=dict(outcomes),
               technical_aborts=0, round_limits=outcomes.get("limit", 0),
               retry_note="Initial run stopped after 229 completed games at an empty-opponent Invasion of Tarkir error. Fixed and reran the same seeds; only the final run is counted.",
               raw_logs="Local JSONL, not published")
    (dest / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--pilot-commit", required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    build(args.raw, args.dest, args.pilot_commit, args.seed)
