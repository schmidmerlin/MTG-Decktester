"""Create a paired-swap report from the completed all-nonland screen."""
import argparse
import csv
import gzip
import html
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from run_gc_all_slots import paired

def exact_p(a,b):
    n=a+b
    return min(1.0,2*sum(math.comb(n,k) for k in range(min(a,b)+1))/2**n) if n else 1.0

def create(p):
    m=json.loads((p/"run.json").read_text())
    if m["status"]!="finished":raise ValueError("Run incomplete")
    variants={v["id"]:v for v in m["variants"]}
    expected={(a,b) for a in m["candidates"] for b in m["nonland_slots"]}
    if {(v["incoming"],v["outgoing"]) for i,v in variants.items() if i!=-1}!=expected:
        raise ValueError("Incomplete swap matrix")
    data=defaultdict(dict)
    with gzip.open(p/"outcomes.csv.gz","rt",newline="") as f:
        for r in csv.DictReader(f):
            i,j=int(r["variant"]),int(r["seed_index"])
            if i not in variants or j in data[i] or r["outcome"] not in ("win","loss","draw","limit"):
                raise ValueError("Invalid outcome")
            data[i][j]=r["outcome"]
    n=m["settings"]["games"];base=data[-1]
    if set(base)!=set(range(n)) or any(set(data[i])!=set(base) for i in variants):
        raise ValueError("Missing paired games")
    records=[]
    for i,v in variants.items():
        if i==-1:continue
        q=paired((data[i][j],base[j]) for j in range(n))
        c=Counter(data[i].values())
        records.append(dict(id=i,incoming=v["incoming"],outgoing=v["outgoing"],lands=v["lands"],
            wins=c["win"],valid=sum(c[x] for x in ("win","loss","draw")),limits=c["limit"],
            paired_n=q["n"],candidate_only=q["candidate_only"],reference_only=q["reference_only"],
            wr=q["candidate_wr"],reference_wr=q["reference_wr"],delta_pp=q["delta_pp"],
            lo_pp=q["lo"],hi_pp=q["hi"],p=exact_p(q["candidate_only"],q["reference_only"])))
    # Holm controls family-wise error across the full matrix.
    ordered=sorted(records,key=lambda r:r["p"]);last=0
    for rank,r in enumerate(ordered):
        last=max(last,min(1.0,(len(ordered)-rank)*r["p"]));r["holm_p"]=last
    records.sort(key=lambda r:(-r["delta_pp"],-r["wr"],r["incoming"],r["outgoing"]))
    out=p/"report";out.mkdir(exist_ok=True)
    with (out/"swaps.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    candidate_summary=[]
    for name in m["candidates"]:
        subset=[r for r in records if r["incoming"]==name]
        ds=[r["delta_pp"] for r in subset]
        best=max(subset,key=lambda r:r["delta_pp"])
        candidate_summary.append(dict(candidate=name,swaps=len(ds),mean_delta_pp=statistics.mean(ds),
            median_delta_pp=statistics.median(ds),positive=sum(d>0 for d in ds),
            best_out=best["outgoing"],best_delta_pp=best["delta_pp"]))
    with (out/"candidates.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(candidate_summary[0]));w.writeheader();w.writerows(candidate_summary)
    c=Counter(base.values());valid=sum(c[x] for x in ("win","loss","draw"))
    summary=dict(baseline=dict(c),baseline_valid=valid,baseline_wr=100*c["win"]/valid,
        variants=len(records),games_per_variant=n,positive=sum(r["delta_pp"]>0 for r in records),
        holm_significant_positive=sum(r["delta_pp"]>0 and r["holm_p"]<.05 for r in records),
        candidates=m["candidates"],slots=m["nonland_slots"],run_sha256=m["run_sha256"],method="Paired win differences, approximate 95% intervals; exact McNemar p and Holm adjustment across all swaps.")
    (out/"swap_validation.json").write_text(json.dumps(dict(status="passed",**summary),indent=2)+"\n")
    esc=html.escape
    rows="".join("<tr>"+"".join("<td>"+esc(str(x))+"</td>" for x in (
        r["incoming"],r["outgoing"],f'{r["wr"]:.2f}%',f'{r["delta_pp"]:+.2f}',
        f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',r["paired_n"],r["wins"],r["valid"],
        r["limits"],f'{r["holm_p"]:.4g}'))+"</tr>" for r in records)
    heads=["In","Out","Deck WR","Δ pp","95% interval","Paired N","Wins","Valid","Limits","Holm p"]
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · Individual swaps</title>
<style>html{-webkit-text-size-adjust:none}body{font:15px system-ui;margin:24px;color:#193044;width:max-content;min-width:900px}table{border-collapse:collapse}td,th{padding:7px 10px;border:1px solid #ccd3db;white-space:nowrap}th{cursor:pointer;background:#263849;color:white;position:sticky;top:0}p{max-width:1050px}input,select{padding:6px;font:inherit}</style>
<h1>Aragorn B4 · Six candidates against all nonlands</h1>
<p>SUMMARY</p><p>Reference retains Jeska’s Will and Spellseeker. Each row is one swap. Starting Town adds a land. All variants share the same game indices. Limits are excluded from paired comparisons.</p>
<p>Intervals are unadjusted and approximate. Holm p adjusts exact paired tests across all swaps. Ranking many swaps can exaggerate the best observed differences. No individual card draw metrics were collected in this screen.</p>
<p><a href="swaps.csv">All swaps CSV</a> · <a href="candidates.csv">Candidate summaries</a> · <a href="swap_validation.json">Validation and summary</a></p>
<label>Search <input id="q"></label> <label>Incoming <select id="inc"><option value="">All</option>OPTIONS</select></label>
<table><thead><tr>HEADS</tr></thead><tbody>ROWS</tbody></table>
<script>const body=document.querySelector('tbody'),q=document.querySelector('#q'),inc=document.querySelector('#inc');
function filter(){for(const r of body.rows)r.hidden=!(r.innerText.toLowerCase().includes(q.value.toLowerCase())&&(!inc.value||r.cells[0].innerText===inc.value))}
q.oninput=inc.onchange=filter;let last=-1,dir=1;
document.querySelectorAll('th').forEach((h,i)=>{h.onclick=()=>{dir=last===i?-dir:1;last=i;
[...body.rows].sort((a,b)=>{let x=a.cells[i].innerText,y=b.cells[i].innerText;
let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return dir*(Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))}).forEach(r=>body.append(r))}});</script></html>"""
    summary_text=f'{len(records)} swaps × {n} attempts. Baseline {c["win"]}/{valid} ({100*c["win"]/valid:.2f}%).'
    page=page.replace("SUMMARY",esc(summary_text)).replace("OPTIONS","".join("<option>"+esc(x)+"</option>" for x in m["candidates"]))
    summary_rows="".join("<li>"+esc(r["candidate"])+f' · mean Δ {r["mean_delta_pp"]:+.2f} pp across {r["swaps"]} swaps · {r["positive"]} positive</li>' for r in candidate_summary)
    page=page.replace("<label>Search", "<h2>Candidate overview</h2><ul>"+summary_rows+"</ul><h2>Individual swaps</h2><label>Search")
    page=page.replace("HEADS","".join("<th>"+esc(x)+"</th>" for x in heads)).replace("ROWS",rows)
    (out/"report.html").write_text(page,encoding="utf8")
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run",type=Path);a=p.parse_args()
    print(json.dumps(create(a.run),indent=2))
