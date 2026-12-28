"""Combine the current screen with compatible V0/V2/V3 factorial results."""
import argparse
import csv
import gzip
import html
import json
from pathlib import Path

from run_spellseeker_out_screen import paired, N, START
from run_spellseeker_factorial import adapter
from report_spellseeker_all_nonlands import exact_p
from paired_swap_validation import validate_paired_report

def load_games(path):
    d={}
    with gzip.open(path,"rt",newline="") as f:
        for r in csv.DictReader(f):
            k,j=r["version"],int(r["seed_index"])
            if j in d.setdefault(k,{}) or r["outcome"] not in ("win","loss","draw","limit"):
                raise ValueError("Invalid game")
            d[k][j]=r["outcome"]
    if any(set(v)!=set(range(N)) for v in d.values()):raise ValueError("Incomplete seeds")
    return d

def main(source,run):
    old=json.loads((source/"run.json").read_text());new=json.loads((run/"run.json").read_text())
    if new["status"]!="finished" or old["settings"]["seed_start"]!=START or new["seed_start"]!=START:
        raise ValueError("Incompatible runs")
    if new["source_run_sha256"]!=old["run_sha256"] or new["model_sha256"]!=old["model"]["model_sha256"]:
        raise ValueError("Model mismatch")
    a,b=load_games(source/"outcomes.csv.gz"),load_games(run/"outcomes.csv.gz")
    versions=[(v,a[v["label"]],"factorial") for v in old["versions"] if v["label"] not in ("V0","Town")]
    versions += [(v,b[v["label"]],"new singles") for v in new["versions"]]
    out=run/"report";out.mkdir(exist_ok=True);rows=[]
    for v,values,origin in versions:
        q=paired((values[j],a["V0"][j]) for j in range(N))
        rows.append(dict(id=v["id"] if origin=="new singles" else v["label"],
            label=v["label"],source=origin,lands=sum(bool(adapter.base.is_land(x)) for x in
                (set(old["reference_deck"])-set(v["removed"]))|set(v["added"])),incoming=" + ".join(v["added"]),outgoing=" + ".join(v["removed"]),
            wins=sum(x=="win" for x in values.values()),valid=sum(x!="limit" for x in values.values()),
            limits=sum(x=="limit" for x in values.values()),paired_n=q["n"],candidate_only=q["candidate_only"],
            reference_only=q["reference_only"],wr=q["candidate_wr"],reference_wr=q["reference_wr"],
            delta_pp=q["delta_pp"],lo_pp=q["lo"],hi_pp=q["hi"],p=exact_p(q["candidate_only"],q["reference_only"])))
    last=0
    for rank,r in enumerate(sorted(rows,key=lambda x:x["p"])):
        last=max(last,min(1,(len(rows)-rank)*r["p"]));r["holm_p"]=last
    rows.sort(key=lambda r:(-r["delta_pp"],r["incoming"],r["outgoing"]))
    with (out/"swaps.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    meta=dict(status="passed",variants=len(rows),games_per_variant=N,source_run_sha256=old["run_sha256"],
              run_sha256=new["run_sha256"],excluded=["Starting Town"],reference_wins=sum(x=="win" for x in a["V0"].values()),
              reference_valid=sum(x!="limit" for x in a["V0"].values()),
              method="Same V0 and shared seeds; historical factorial and new singles. Holm across all displayed comparisons.")
    (out/"swap_validation.json").write_text(json.dumps(meta,indent=2)+"\n")
    e=html.escape
    body="".join("<tr>"+"".join("<td>"+e(str(x))+"</td>" for x in [
        r["incoming"],r["outgoing"],r["source"],f'{r["wr"]:.2f}%',f'{r["delta_pp"]:+.2f}',
        f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',r["paired_n"],r["limits"],f'{r["holm_p"]:.3g}'])+"</tr>" for r in rows)
    heads=["In","Out","Source","Paired WR","Δ vs V0 (pp)","95% interval","Paired N","Limits","Holm p"]
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · Combined screen</title>
<style>html{-webkit-text-size-adjust:none}body{font:15px system-ui;margin:24px;color:#193044;width:max-content;min-width:900px}table{border-collapse:collapse}td,th{border:1px solid #bcc6d0;padding:8px}th{background:#263849;color:white;cursor:pointer}p{max-width:1050px}input,select{padding:6px}</style>
<h1>Aragorn B4 · Combined V0 screen</h1>
<p>V0: REF wins/VALID valid. 500 attempts per version. New individual swaps and the earlier compatible V0/V2/V3 results share seeds and pilot. Starting Town is excluded. Paired WR and differences use valid shared games. Intervals are approximate and unadjusted; Holm p covers all displayed comparisons.</p>
<p><a href="swaps.csv">All results CSV</a> · <a href="swap_validation.json">Validation</a></p>
<label>Search <input id="q"></label> <label>Source <select id="src"><option>All</option><option>new singles</option><option>factorial</option></select></label>
<table><thead><tr>HEAD</tr></thead><tbody>BODY</tbody></table>
<script>const body=document.querySelector('tbody'),q=document.querySelector('#q'),src=document.querySelector('#src');
function filter(){for(const r of body.rows)r.hidden=!(r.innerText.toLowerCase().includes(q.value.toLowerCase())&&(src.value==='All'||r.cells[2].innerText===src.value))}
q.oninput=src.onchange=filter;let last=-1,dir=1;document.querySelectorAll('th').forEach((h,i)=>{h.onclick=()=>{dir=last===i?-dir:1;last=i;[...body.rows].sort((a,b)=>{let x=a.cells[i].innerText,y=b.cells[i].innerText;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return dir*(Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))}).forEach(r=>body.append(r))}});</script></html>"""
    page=page.replace("REF",str(meta["reference_wins"])).replace("VALID",str(meta["reference_valid"]))
    page=page.replace("HEAD","".join("<th>"+e(x)+"</th>" for x in heads)).replace("BODY",body)
    (out/"report.html").write_text(page)
    validate_paired_report(out)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("run",type=Path);a=p.parse_args()
    main(a.source,a.run)
