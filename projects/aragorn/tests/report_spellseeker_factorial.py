"""Summarise the V0-based branch comparisons and their interactions."""
import argparse
import csv
import gzip
import html
import json
import math
from pathlib import Path

from run_gc_all_slots import paired
from report_spellseeker_all_nonlands import exact_p
from paired_swap_validation import validate_paired_report

def write_csv(path,rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main(p):
    m=json.loads((p/"run.json").read_text())
    if m["status"]!="finished":raise ValueError("Incomplete run")
    n=m["settings"]["games"];vs=m["versions"];outcomes={v["label"]:{} for v in vs}
    with gzip.open(p/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            a,j=r["version"],int(r["seed_index"])
            if j in outcomes[a] or r["outcome"] not in ("win","loss","draw","limit"):raise ValueError("Invalid game")
            outcomes[a][j]=r["outcome"]
    if any(set(x)!=set(range(n)) for x in outcomes.values()):raise ValueError("Missing seeds")
    out=p/"report";out.mkdir(exist_ok=True)
    rows=[];interactions=[]
    for v in vs[1:]:
        label=v["label"];q=paired((outcomes[label][j],outcomes["V0"][j]) for j in range(n))
        rows.append(dict(id=v["id"],incoming=label,outgoing=" + ".join(v["removed"]),
            added=" + ".join(v["added"]),lands=v["lands"],wins=sum(x=="win" for x in outcomes[label].values()),
            valid=sum(x!="limit" for x in outcomes[label].values()),limits=sum(x=="limit" for x in outcomes[label].values()),
            paired_n=q["n"],candidate_only=q["candidate_only"],reference_only=q["reference_only"],
            wr=q["candidate_wr"],reference_wr=q["reference_wr"],delta_pp=q["delta_pp"],lo_pp=q["lo"],hi_pp=q["hi"],
            p=exact_p(q["candidate_only"],q["reference_only"])))
        a,b=v["component2"],v["component3"]
        if a:
            diffs=[]
            for j in range(n):
                z=[outcomes[x][j] for x in (label,a,b,"V0")]
                if "limit" not in z:diffs.append(int(z[0]=="win")-int(z[1]=="win")-int(z[2]=="win")+int(z[3]=="win"))
            mean=sum(diffs)/len(diffs)
            se=math.sqrt(sum((x-mean)**2 for x in diffs)/(len(diffs)-1)/len(diffs))
            item=dict(version=label,component2=a,component3=b,n=len(diffs),
                      interaction_pp=100*mean,lo_pp=100*(mean-1.96*se),hi_pp=100*(mean+1.96*se))
            for target in (a,b):
                q2=paired((outcomes[label][j],outcomes[target][j]) for j in range(n))
                item["delta_vs_"+target]=q2["delta_pp"]
            interactions.append(item)
    # Interaction columns have different component names, so use stable keys.
    for r in interactions:
        r["delta_vs_component2"]=r.pop("delta_vs_"+r["component2"])
        r["delta_vs_component3"]=r.pop("delta_vs_"+r["component3"])
    last=0
    for rank,r in enumerate(sorted(rows,key=lambda x:x["p"])):
        last=max(last,min(1,(len(rows)-rank)*r["p"]));r["holm_p"]=last
    write_csv(out/"swaps.csv",rows);write_csv(out/"interactions.csv",interactions)
    meta=dict(status="passed",variants=len(rows),games_per_variant=n,run_sha256=m["run_sha256"],
              reference_wr=100*sum(x=="win" for x in outcomes["V0"].values())/sum(x!="limit" for x in outcomes["V0"].values()),
              excluded=m["settings"]["excluded"],method="All rows compared with V0; interactions are differences of paired differences.")
    (out/"swap_validation.json").write_text(json.dumps(meta,indent=2)+"\n")
    e=html.escape
    def table(headers,values):
        return "<table><thead><tr>"+"".join("<th>"+e(h)+"</th>" for h in headers)+"</tr></thead><tbody>"+ "".join(
            "<tr>"+"".join("<td>"+e(str(x))+"</td>" for x in row)+"</tr>" for row in values)+"</tbody></table>"
    main_table=table(["Version","Added","Removed","WR","Δ vs V0 (pp)","95% interval","Paired N","Limits"],
        [(r["incoming"],r["added"],r["outgoing"],f'{r["wr"]:.2f}%',f'{r["delta_pp"]:+.2f}',
          f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',r["paired_n"],r["limits"]) for r in rows])
    inter_table=table(["Combination","Δ vs V2","Δ vs V3","Interaction (pp)","95% interval","N"],
        [(r["version"],f'{r["delta_vs_component2"]:+.2f}',f'{r["delta_vs_component3"]:+.2f}',
          f'{r["interaction_pp"]:+.2f}',f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',r["n"]) for r in interactions])
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · V0 branches</title>
<style>html{-webkit-text-size-adjust:none}body{font:16px system-ui;margin:24px;color:#193044;width:max-content;min-width:900px}table{border-collapse:collapse}td,th{border:1px solid #bcc6d0;padding:8px}th{background:#263849;color:white;cursor:pointer}p{max-width:1000px}</style>
<h1>Aragorn B4 · V0 branches · N=500</h1><p>Reference WR: REF%. All changes are made directly to V0. V2 and V3 combinations exclude double removal of Torens. Intervals are paired, approximate and unadjusted.</p>
<p><a href="swaps.csv">Comparisons</a> · <a href="interactions.csv">Interactions</a> · <a href="swap_validation.json">Validation</a></p>
MAIN<h2>Combined versions</h2><p>Interaction = combined effect minus both individual effects, measured on the same seeds. This is exploratory.</p>INTER</html>"""
    (out/"report.html").write_text(page.replace("REF",f'{meta["reference_wr"]:.2f}').replace("MAIN",main_table).replace("INTER",inter_table))
    validate_paired_report(out)

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("run",type=Path);main(a.parse_args().run)
