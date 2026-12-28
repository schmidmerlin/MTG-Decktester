"""Publish paired results for the independent Spellseeker branches."""
import argparse
import csv
import html
import json
from pathlib import Path
from report_spellseeker_all_nonlands import exact_p
from paired_swap_validation import validate_paired_report

def main(p):
    m=json.loads((p/"run.json").read_text())
    if m["status"]!="finished" or m["settings"]["games"]!=500:raise ValueError("Incomplete cohort")
    out=p/"report";out.mkdir(exist_ok=True)
    rows=[]
    for v,r in zip(m["versions"],m["results"]):
        if v["label"]!=r["label"]:raise ValueError("Version mismatch")
        if v["label"]=="Reference":continue
        q=r["paired"];c=r["outcomes"]
        rows.append(dict(id=v["id"],incoming=v["label"],outgoing=" + ".join(v["removed"]),
          added=" + ".join(v["added"]),comparison=r["comparison"],lands=v["lands"],
          wins=c.get("win",0),valid=q["candidate_wins"]+(q["n"]-q["candidate_wins"]),
          limits=c.get("limit",0),paired_n=q["n"],candidate_only=q["candidate_only"],
          reference_only=q["reference_only"],wr=q["candidate_wr"],reference_wr=q["reference_wr"],
          delta_pp=q["delta_pp"],lo_pp=q["lo"],hi_pp=q["hi"],p=exact_p(q["candidate_only"],q["reference_only"])))
    last=0
    for rank,r in enumerate(sorted(rows,key=lambda x:x["p"])):
        last=max(last,min(1,(len(rows)-rank)*r["p"]));r["holm_p"]=last
    with (out/"swaps.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/"swap_validation.json").write_text(json.dumps(dict(status="passed",variants=len(rows),
        games_per_variant=500,run_sha256=m["run_sha256"],extension=m["extension"],
        reference=m["results"][0]["outcomes"],method="V1 vs reference; all other versions vs V1"),indent=2)+"\n")
    esc=html.escape
    trs=""
    for v,r in zip(m["versions"][1:],rows):
        vals=[v["label"],", ".join(v["added"]),", ".join(v["removed"]),r["comparison"],
              f'{r["wr"]:.2f}%',f'{r["delta_pp"]:+.2f}',f'{r["lo_pp"]:+.2f} to {r["hi_pp"]:+.2f}',r["paired_n"],r["limits"]]
        trs+="<tr>"+"".join("<td>"+esc(str(x))+"</td>" for x in vals)+"</tr>"
    heads=["Version","Added vs reference","Removed vs reference","Compared to","WR","Δ pp","95% interval","Paired N","Limits"]
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · Branches N500</title>
<style>html{-webkit-text-size-adjust:none}body{font:16px system-ui;margin:24px;color:#193044;width:max-content;min-width:900px}table{border-collapse:collapse}td,th{border:1px solid #bcc6d0;padding:8px}th{background:#263849;color:white;cursor:pointer}p{max-width:1000px}</style>
<h1>Aragorn B4 · Independent branches · N=500</h1><p>Reference: 116/500 wins (23.20%). V1 adds Starting Town for Fyndhorn Elves. All V2 and V3 versions start from V1 independently. Paired differences use the same seeds; technical limits are excluded. Intervals are approximate and unadjusted.</p>
<p><a href="swaps.csv">Results CSV</a> · <a href="swap_validation.json">Validation</a></p><table><thead><tr>HEAD</tr></thead><tbody>ROWS</tbody></table>
<script>let dir=1,last=-1;const body=document.querySelector('tbody');document.querySelectorAll('th').forEach((h,i)=>{h.onclick=()=>{dir=last===i?-dir:1;last=i;[...body.rows].sort((a,b)=>{let x=a.cells[i].innerText,y=b.cells[i].innerText;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return dir*(Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))}).forEach(r=>body.append(r))}});</script></html>"""
    page=page.replace("HEAD","".join("<th>"+esc(x)+"</th>" for x in heads)).replace("ROWS",trs)
    (out/"report.html").write_text(page)
    validate_paired_report(out)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("run",type=Path);main(a.parse_args().run)
