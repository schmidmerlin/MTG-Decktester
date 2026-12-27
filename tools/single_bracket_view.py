"""Build a focused single-bracket report from a randomswap result directory."""
import argparse
import csv
import html
import json
from pathlib import Path
from card_inspect import attach

METRICS = ("overall", "drawn", "played", "t4", "tutored")


def number(v):
    return float(v) if v not in ("", None) else None


def inspect_data(rows, sources, summary, bracket):
    result = {}
    for row in rows:
        name = row["card"]
        metrics = {}
        for m in METRICS:
            metrics[m.title()] = {k: number(row.get(m+"_"+k)) for k in ("n", "wins", "wr", "lo", "hi")}
        view = dict(metrics=metrics, rank_sum=number(row.get("rank_sum")),
                    ranks={m.title(): number(row.get(m+"_rank")) for m in ("drawn","played","t4")},
                    sources=[s for s in sources if s["bracket"] == bracket and s["card"] == name],
                    ordinals=[o for o in summary.get("draw_ordinal_histograms", [])
                              if o["bracket"] == bracket and o["card"] == name],
                    extra="Origin: "+row["origin"]+" · Category: "+row["category"])
        for c in summary.get("comparison", []):
            if c["card"] == name:
                v = c.get("gc_replacement", {})
                view["comparison"] = c["status"] + (f' · paired Δ {v["delta_pp"]:+.1f} pp (N={v["n"]})' if v.get("delta_pp") is not None else "")
        result[name] = {"brackets": {bracket: view}}
    return result


def build(run, bracket):
    from render_report_shell import render_run
    return render_run(run, bracket)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--bracket", choices=("B3", "B4"), required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(build(a.run, a.bracket), encoding="utf8")
