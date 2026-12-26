"""Per-run combined card report for Lab JSONL logs."""
import argparse
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path


def wilson(w, n):
    if not n:
        return None, None
    z = 1.96
    p = w / n
    d = 1 + z*z/n
    mid = (p + z*z/(2*n))/d
    radius = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return 100*(mid-radius), 100*(mid+radius)


def report(paths):
    cards = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    cohort = None
    seen = set()
    specs = {}
    outcomes = defaultdict(int)
    for path in paths:
        with path.open(encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                g = json.loads(line)
                outcomes[g.get("outcome", "missing")] += 1
                meta = g.get("swap_log")
                if not meta:
                    if g.get("outcome") in ("win", "loss", "draw"):
                        raise ValueError("Missing swap metadata")
                    continue
                if cohort is None:
                    cohort = meta["cohort"]
                if cohort != meta["cohort"]:
                    raise ValueError("Mixed cohorts")
                key = (tuple(sorted(meta["deck_slots"])), g["seed"])
                if key in seen:
                    raise ValueError("Duplicate game")
                seen.add(key)
                specs.update(meta["card_specs"])
                for name in meta["deck_slots"]:
                    cards[name]
                if g.get("outcome") not in ("win", "loss", "draw"):
                    continue
                win = int(g["outcome"] == "win")
                for name, rec in g["records"].items():
                    access = rec["access"]
                    natural = bool(access and (access[1] in ("opening", "turn")
                                              or str(access[1]).startswith("engine:")))
                    for metric, applies in (("overall", True), ("drawn", natural),
                                            ("played", rec["played"] is not None),
                                            ("t4", natural and access[0] <= 4)):
                        if applies:
                            cards[name][metric][0] += 1
                            cards[name][metric][1] += win
                for kind in ("land", "ramp", "unit"):
                    # Lab groups use mutually exclusive kinds; exclude commander.
                    n = sum(specs[k]["kind"] == kind for k in meta["deck_slots"][1:])
                    counts[kind][n][0] += 1
                    counts[kind][n][1] += win
    valid = sum(outcomes.get(k, 0) for k in ("win", "loss", "draw"))
    base_wr = 100 * outcomes.get("win", 0) / valid if valid else 0
    rows = []
    for name, metrics in sorted(cards.items()):
        row = dict(card=name, kind=specs[name]["kind"])
        for metric in ("overall", "drawn", "played", "t4"):
            n, w = metrics.get(metric, [0, 0])
            row.update({metric+"_n": n, metric+"_wins": w,
                        metric+"_wr": 100*w/n if n else None})
        row["coverage_target_met"] = row["drawn_n"] >= 100 and row["t4_n"] >= 40
        row["situationality_review"] = (
            "Review" if row["drawn_n"] >= 100 and
            (row["played_n"] / row["drawn_n"] < .35 or
             (row["played_n"] >= 20 and
              base_wr > 0 and abs(row["played_wr"] - row["drawn_wr"]) >= .25 * base_wr))
            else "Unassessed")
        rows.append(row)
    for metric in ("drawn", "played", "t4"):
        eligible = sorted((r for r in rows if r[metric+"_n"] >= 20),
                          key=lambda r: -r[metric+"_wr"])
        last, rank = None, None
        for i, row in enumerate(eligible, 1):
            if row[metric+"_wr"] != last:
                rank = i
                last = row[metric+"_wr"]
            row[metric+"_rank"] = rank
    for row in rows:
        ranks = [row.get(m+"_rank") for m in ("drawn", "played", "t4")]
        row["rank_sum"] = sum(ranks) if all(ranks) else None
    return dict(cohort=cohort, outcomes=dict(outcomes), base_wr=base_wr, cards=rows,
                composition={k: {n: dict(n=v[0], wins=v[1], wr=100*v[1]/v[0])
                                 for n,v in groups.items()} for k,groups in counts.items()})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("logs", nargs="+", type=Path)
    p.add_argument("--out", required=True, type=Path, help="New output directory")
    a = p.parse_args()
    data = report(a.logs)
    a.out.mkdir(exist_ok=False, parents=True)
    (a.out/"summary.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    fields = ["card", "kind"] + [m+"_"+v for m in ("overall","drawn","played","t4")
                                for v in ("n","wins","wr")] + ["drawn_rank","played_rank","t4_rank","rank_sum","coverage_target_met","situationality_review"]
    with (a.out/"cards.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data["cards"])


if __name__ == "__main__":
    main()
