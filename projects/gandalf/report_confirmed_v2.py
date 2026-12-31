"""Summarise the confirmed-v2 screen. Preserve per-arm CSVs and raw logs locally."""
import csv
import gzip
import html
import json
import math
from collections import Counter
from pathlib import Path
from .audit import HERE
from .pool_review import data
from .rules import spell_type

def interval(w,n):
    if not n: return ""
    z=1.95996398454; p=w/n; d=1+z*z/n
    c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return f"{100*(c-h):.2f}–{100*(c+h):.2f}%"

def render(src,dst):
    s=json.loads((src/"manifest.json").read_text())
    labels=s["executed_labels"]; stats={}; outcomes=Counter(); composition=Counter()
    from .alpha_pilot import AlphaPilot
    cards_data=AlphaPilot().data
    from .run_confirmed_v2 import IN, OUT
    for label in labels:
        main=list(s["reference"])
        if label != "baseline":
            idx=int(label.split("-")[1])
            main=[IN[idx] if n==OUT[0] else n for n in main]
        names=main+["Gandalf, Party Guest"]
        with gzip.open(src/(label+".jsonl.gz"),"rt") as f:
            counts=Counter(json.loads(line)["outcome"] for line in f)
        outcomes.update(counts)
        valid=sum(counts[k] for k in ("win","loss","draw"))
        types=[spell_type(cards_data[n]).split() for n in main]
        for category,count in (("lands",sum("Land" in t for t in types)),
                               ("creatures",sum("Creature" in t for t in types)),
                               ("ramp",sum(n in {"Sol Ring","Arcane Signet","Izzet Signet","Talisman of Progress","Talisman of Creativity","Relic of Legends","Jeska's Will"} for n in main))):
            composition[(category,count,"n")]+=valid
            composition[(category,count,"wins")]+=counts["win"]
        for n in names:
            a=stats.setdefault(n,Counter())
            a["overall_n"]+=valid; a["overall_wins"]+=counts["win"]
        for r in csv.DictReader((src/(label+"-cards.csv")).open()):
            a=stats[r["card"]]
            for k in ("drawn","played","t4"):
                a[k+"_n"]+=int(r[k+"_n"]); a[k+"_wins"]+=int(r[k+"_wins"])
    records=[]
    for card,a in stats.items():
        origin="Main" if card in s["reference"] or card=="Gandalf, Party Guest" else "Candidate"
        row={"card":card,"bracket":"B3","origin":origin,"category":"Utility"}
        for k in ("overall","drawn","played","t4"):
            n,w=a[k+"_n"],a[k+"_wins"]
            ci=interval(w,n)
            z=1.95996398454
            if n:
                d=1+z*z/n; c=(w/n+z*z/(2*n))/d
                h=z*math.sqrt((w/n)*(1-w/n)/n+z*z/(4*n*n))/d
                lo,hi=100*(c-h),100*(c+h)
            else: lo=hi=""
            row.update({k+"_n":n,k+"_wins":w,k+"_wr":100*w/n if n else "",
                        k+"_lo":lo,k+"_hi":hi})
        for k in ("n","wins","wr","lo","hi"): row["tutored_"+k]=""
        records.append(row)
    for k in ("drawn","played","t4"):
        for r in records:
            r[k+"_rank"]=1+sum(bool(q[k+"_n"]) and q[k+"_wr"]>r[k+"_wr"]
                for q in records) if r[k+"_n"] else ""
    for r in records:
        v=[r[k+"_rank"] for k in ("drawn","played","t4")]
        r["rank_sum"]=sum(v) if all(v) else ""
    records.sort(key=lambda r:(r["origin"]!="Main", -(r["drawn_wr"] or 0),r["card"]))
    dst.mkdir(parents=True,exist_ok=True)
    with (dst/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0])); w.writeheader(); w.writerows(records)
    (dst/"summary.json").write_text(json.dumps({k:s[k] for k in ("bracket","n_per_arm","seed","incoming","outgoing","reference","completed","remaining_arms","remaining_games","status","games")} | {"outcomes":dict(outcomes),"technical_limits":outcomes["limit"],"unmeasured_metrics":["tutored"]},indent=2)+"\n")
    (dst/"selection.json").write_text(json.dumps({k:s[k] for k in ("incoming","outgoing","executed_labels")},indent=2)+"\n")
    with (dst/"sources.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["card","source","drawn_n"])
        for r in records: w.writerow([r["card"],"natural_or_fetch",r["drawn_n"]])
    with (dst/"composition.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["category","count","n","wins","wr"])
        for category,count in sorted({(c,n) for c,n,k in composition}):
            n=composition[(category,count,"n")]; wins=composition[(category,count,"wins")]
            w.writerow([category,count,n,wins,100*wins/n if n else ""])
    rows=[]
    for r in records:
        cells=[html.escape(r["card"]),r["origin"]]
        for k in ("drawn","played","t4"):
            cells.extend([f'{r[k+"_wr"]:.2f}%' if r[k+"_n"] else "—",str(r[k+"_n"])])
        cells.append(str(r["rank_sum"] or "—"))
        rows.append("<tr>"+"".join("<td>"+c+"</td>" for c in cells)+"</tr>")
    pairs=[]
    for r in sorted(s["completed"],key=lambda r:-r["delta_pp"]):
        pairs.append("<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in
            (r["incoming"],r["outgoing"],f'{r["delta_pp"]:+.2f}',r["paired_n"],r["gained"],r["lost"]))+"</tr>")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf confirmed v2 B3</title>
<style>body{font:16px system-ui;margin:24px;max-width:1200px}td,th{padding:7px;border:1px solid #ddd;text-align:left}table{border-collapse:collapse}th{cursor:pointer;background:#ddd}tr:nth-child(even){background:#f5f5f5}</style>
<h1>Gandalf · Confirmed v2 · B3</h1>
<p>Confirmed: Approach replaces Izzet Signet; Unexpected Windfall replaces Archmage Emeritus. Arcane Signet is protected.</p>
<p>500 games per arm, 5,000 total. Nine candidates tested against Ral, Monsoon Mage only. 36 arms remain. Same seeds and seats, valid paired results for differences. Limits excluded.</p>
<p><a href="cards.csv">All card metrics</a> · <a href="summary.json">Run summary</a></p>
<h2>Paired deck comparisons</h2><table><tr><th>In</th><th>Out</th><th>Delta pp</th><th>Pairs</th><th>Gained</th><th>Lost</th></tr>"""+"".join(pairs)+"""</table>
<p>Small changes are uncertain. No additional swaps are confirmed by this screen.</p>
<h2>All observed cards</h2><p>Conditional rates pool the ten arms. Drawn includes retained opening, natural and fetched cards. Played includes casts and land plays. T4 includes access through the end of the pilot's fourth turn. Cards are counted once per game per metric. Limits are excluded. Tutor access is not separately measured in this runner.</p>
<input placeholder="Filter cards" oninput="document.querySelectorAll('#cards tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase()))">
<table id="cards"><thead><tr><th>Card</th><th>Origin</th><th>Drawn WR</th><th>Drawn N</th><th>Played WR</th><th>Played N</th><th>T4 WR</th><th>T4 N</th><th>Rank sum</th></tr></thead><tbody>"""+"".join(rows)+"""</tbody></table>
<script>document.querySelectorAll('#cards th').forEach((h,i)=>h.onclick=()=>{let b=document.querySelector('#cards tbody'),d=h.dataset.d==='1'?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*a.cells[i].textContent.localeCompare(c.cells[i].textContent,undefined,{numeric:true})).forEach(r=>b.append(r))})</script></html>"""
    (dst/"report.html").write_text(page)

if __name__=="__main__":
    render(HERE/"results/confirmed-v2-b3-n500",HERE/"results/confirmed-v2-b3-n500/public")
