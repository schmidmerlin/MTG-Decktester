"""Report final vs old and single reversions using the common confirmation seeds."""
import argparse
import csv
import gzip
import html
import json
from pathlib import Path

from confirm_spellseeker_chord_arwen import paired, N
from report_spellseeker_all_nonlands import exact_p
from paired_swap_validation import validate_paired_report

FINAL="V2a+V3a"

def load(path):
    data={}
    with gzip.open(path,"rt",newline="") as f:
        for r in csv.DictReader(f):
            v,j=r["version"],int(r["seed_index"])
            if j in data.setdefault(v,{}):raise ValueError("Duplicate game")
            data[v][j]=r["outcome"]
    if any(set(d)!=set(range(N)) for d in data.values()):raise ValueError("Missing seeds")
    return data

def main(source,rev):
    m=json.loads((rev/"run.json").read_text())
    old=json.loads((source/"run.json").read_text())
    if m["source_run_sha256"]!=old["run_sha256"]:raise ValueError("Mismatch")
    d=load(source/"outcomes.csv.gz");d.update(load(rev/"outcomes.csv.gz"))
    out=rev/"report";out.mkdir(exist_ok=True)
    labels={"V0":"Old main",FINAL:"Proposed final","V3a":"Restore Torens","V2a":"Restore Welcoming Vampire"}
    rows=[]
    for v in ("V0","V3a","V2a"):
        q=paired((d[v][j],d[FINAL][j]) for j in range(N))
        rows.append(dict(id=v,incoming=labels[v],outgoing="Proposed final",lands=36,
            wins=sum(x=="win" for x in d[v].values()),valid=sum(x!="limit" for x in d[v].values()),
            limits=sum(x=="limit" for x in d[v].values()),paired_n=q["n"],
            candidate_only=q["candidate_only"],reference_only=q["reference_only"],wr=q["candidate_wr"],
            reference_wr=q["reference_wr"],delta_pp=q["delta_pp"],lo_pp=q["lo"],hi_pp=q["hi"],
            p=exact_p(q["candidate_only"],q["reference_only"])))
    last=0
    for i,r in enumerate(sorted(rows,key=lambda r:r["p"])):
        last=max(last,min(1,(len(rows)-i)*r["p"]));r["holm_p"]=last
    with (out/"swaps.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(status="passed",variants=3,games_per_variant=N,source_run_sha256=old["run_sha256"],
                 run_sha256=m["run_sha256"],method="All comparisons vs proposed final; fresh paired seeds.")
    (out/"swap_validation.json").write_text(json.dumps(summary,indent=2)+"\n")
    e=html.escape
    body="".join("<tr>"+"".join("<td>"+e(str(x))+"</td>" for x in [r["incoming"],
        f'{r["wr"]:.2f}%',f'{r["delta_pp"]:+.2f}',f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',
        r["paired_n"],r["limits"]])+"</tr>" for r in rows)
    f=sum(x=="win" for x in d[FINAL].values());n=sum(x!="limit" for x in d[FINAL].values())
    page=f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · Final and reversions</title>
<style>html{{-webkit-text-size-adjust:none}}body{{font:16px system-ui;margin:24px;color:#193044;width:max-content;min-width:900px}}table{{border-collapse:collapse}}td,th{{border:1px solid #bcc6d0;padding:9px}}th{{background:#263849;color:white}}p{{max-width:950px}}</style>
<h1>Aragorn B4 · Final and reversions</h1><p>Proposed final: Chord of Calling for Torens and Aragorn and Arwen for Welcoming Vampire. {N} fresh attempts per version. Proposed final: {f}/{n} valid wins ({100*f/n:.2f}%).</p>
<p>All differences below are relative to the proposed final. Paired games exclude technical limits. Intervals are approximate and unadjusted.</p>
<table><tr><th>Version</th><th>Paired WR</th><th>Δ vs final (pp)</th><th>95% interval</th><th>Paired N</th><th>Limits</th></tr>{body}</table>
<p><a href="swaps.csv">Paired statistics</a> · <a href="swap_validation.json">Validation</a></p></html>"""
    (out/"report.html").write_text(page)
    validate_paired_report(out)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("reversions",type=Path);p=a.parse_args()
    main(p.source,p.reversions)
