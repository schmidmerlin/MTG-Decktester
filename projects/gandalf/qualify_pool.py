"""Freeze user-directed Gandalf candidate exclusions from the saved B3 cohort."""
import csv
import json
from pathlib import Path
from .audit import HERE
from .pool_review import inventory, EXTRA_TURNS

# Karn's legendary sorcery benefits from the commander and can also bounce.
KEEP_TURNS = {"Temporal Manipulation", "Time Stretch", "Karn's Temporal Sundering"}
SOURCE = HERE / "results/pool_b3_exploration/cards.csv"
DEST = HERE / "pool_qualification.json"


def build():
    with SOURCE.open(newline="") as f:
        stats = {r["card"]: r for r in csv.DictReader(f)}
    rows = {}
    for item in inventory():
        n = item["card"]
        if n not in stats:
            continue
        s = stats[n]
        wr = float(s["drawn_wr"]) if s["drawn_wr"] else None
        count = int(s["drawn_n"])
        reason = ""
        if not item["eligible"]:
            reason = item["exclusion"]
        elif wr is not None and wr < 30:
            reason = "WR Drawn below 30%"
        elif n in EXTRA_TURNS and n not in KEEP_TURNS:
            reason = "Extra-turn limit: three pool options retained"
        elif n in KEEP_TURNS and n in EXTRA_TURNS:
            reason = "Retained extra-turn option"
        excluded = bool(reason and reason != "Retained extra-turn option")
        rows[n] = dict(origin=s["origin"], drawn_n=count, drawn_wr=wr,
                       pool_eligible=not excluded, reason=reason)
    return dict(metric="WR Drawn", threshold=30, cohort="pool_b3_exploration",
                baseline_unchanged=True, cards=rows)


def qualified_candidates():
    qualification = json.loads(DEST.read_text())["cards"]
    return [r["card"] for r in inventory()
            if r["eligible"] and not r["original_main"]
            and qualification.get(r["card"], {}).get("pool_eligible", False)]


if __name__ == "__main__":
    DEST.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n")
