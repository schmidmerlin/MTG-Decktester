"""Checks shared exploratory reports before publication."""
import csv
import json
import math
from pathlib import Path


def validate_report(folder, expected_cards, coverage_cards=(), bracket="B4", require_coverage=False):
    folder = Path(folder)
    with (folder / "cards.csv").open(encoding="utf8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["bracket"] == bracket]
    summary = json.loads((folder / "summary.json").read_text(encoding="utf8"))
    unmeasured = set(summary.get("unmeasured_metrics", []))
    required = {"card", "origin", "category", "rank_sum"}
    for metric in ("overall", "drawn", "played", "t4", "tutored"):
        required.update(metric + "_" + k for k in ("n", "wins", "wr", "lo", "hi"))
    required.update(m + "_rank" for m in ("drawn", "played", "t4"))
    if not rows or not required <= rows[0].keys():
        raise ValueError("Missing report metrics")
    names = [r["card"] for r in rows]
    if len(set(names)) != len(names) or set(names) != set(expected_cards):
        raise ValueError("Report card list differs from the test pool")
    for r in rows:
        for metric in ("overall", "drawn", "played", "t4", "tutored"):
            if metric == "tutored" and metric in unmeasured:
                if any(r[metric+"_"+k] != "" for k in ("n", "wins", "wr", "lo", "hi")):
                    raise ValueError("Unmeasured tutor metric must be blank")
                continue
            n, wins = int(r[metric+"_n"]), int(r[metric+"_wins"])
            if not 0 <= wins <= n: raise ValueError("Invalid counts: " + r["card"])
            if n:
                wr, lo, hi = (float(r[metric+"_"+x]) for x in ("wr", "lo", "hi"))
                if not all(math.isfinite(x) for x in (wr, lo, hi)) or abs(wr-100*wins/n)>1e-7 or not -1e-7 <= lo <= wr+1e-7 or not wr-1e-7 <= hi <= 100+1e-7:
                    raise ValueError("Invalid rate or interval: " + r["card"])
        ranks = [r[m+"_rank"] for m in ("drawn", "played", "t4")]
        if all(ranks):
            if int(r["rank_sum"]) != sum(map(int, ranks)): raise ValueError("Invalid rank sum")
        elif r["rank_sum"]:
            raise ValueError("Rank sum without all ranks")
    by_name = {r["card"]: r for r in rows}
    low = sorted(n for n in coverage_cards if int(by_name[n]["drawn_n"]) < 100 or int(by_name[n]["t4_n"]) < 40)
    if require_coverage and low: raise ValueError("Insufficient coverage: " + str(low))
    summary = json.loads((folder / "summary.json").read_text(encoding="utf8"))
    if "technical_limits" not in summary or "outcomes" not in summary:
        raise ValueError("Missing outcome accounting")
    page = (folder / "report.html").read_text(encoding="utf8")
    if not all(x in page for x in ("Drawn N", "Played N", "T4 N", "Rank sum")):
        raise ValueError("Missing standard HTML columns")
    for file in ("sources.csv", "selection.json", "composition.csv"):
        if not (folder / file).is_file(): raise ValueError("Missing report file: " + file)
    return dict(status="passed", cards=len(rows), below_target=low)
