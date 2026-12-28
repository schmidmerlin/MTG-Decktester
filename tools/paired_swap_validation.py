"""Validate a paired individual-swap report for publication."""
import csv
import json
import math
from pathlib import Path


def validate_paired_report(folder):
    p=Path(folder)
    meta=json.loads((p/"swap_validation.json").read_text(encoding="utf8"))
    if meta.get("status")!="passed":raise ValueError("Paired report not validated")
    with (p/"swaps.csv").open(encoding="utf8",newline="") as f: rows=list(csv.DictReader(f))
    required={"id","incoming","outgoing","lands","wins","valid","limits","paired_n",
              "candidate_only","reference_only","wr","reference_wr","delta_pp","lo_pp","hi_pp","p","holm_p"}
    if not rows or not required <= rows[0].keys():raise ValueError("Missing paired metrics")
    if len(rows)!=meta["variants"] or len({(r["incoming"],r["outgoing"]) for r in rows})!=len(rows):
        raise ValueError("Incomplete or duplicate swaps")
    if "candidates" in meta and "slots" in meta:
        if {(r["incoming"],r["outgoing"]) for r in rows}!={(a,b) for a in meta["candidates"] for b in meta["slots"]}:
            raise ValueError("Incomplete swap matrix")
    for r in rows:
        n=int(r["paired_n"]);a=int(r["candidate_only"]);b=int(r["reference_only"])
        if not 0<n<=meta["games_per_variant"] or min(a,b)<0 or a+b>n:
            raise ValueError("Invalid paired counts")
        if abs(float(r["delta_pp"])-100*(a-b)/n)>1e-7:
            raise ValueError("Invalid paired difference")
        if not all(math.isfinite(float(r[k])) for k in ("wr","reference_wr","lo_pp","hi_pp","p","holm_p")):
            raise ValueError("Nonfinite paired metric")
        if not 0<=float(r["p"])<=float(r["holm_p"])<=1:raise ValueError("Invalid p value")
    if not (p/"report.html").is_file():raise ValueError("Missing paired report")
    return dict(status="passed",variants=len(rows))
