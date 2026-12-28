"""Build a sortable report from the completed sequential B4 run."""
import argparse
import csv
import gzip
import html
import json
from collections import Counter, defaultdict
from pathlib import Path

import run_spellseeker_followup as seq
from report_randomswap import category

def report(run):
    manifest = json.loads((run / "run.json").read_text())
    if manifest["status"] != "finished":
        raise ValueError("Only finished runs can be reported")
    versions = manifest["versions"]
    cmd = seq.adapter.base.common.zones["Commander"][0] if hasattr(seq.adapter.base, "common") else "Aragorn, the Uniter"
    main = set(seq.adapter.base.engine.original_main)
    decks = {v["id"]: (main-set(v["removed"])) | set(v["added"]) | {cmd} for v in versions}
    names = sorted(set.union(*decks.values()), key=str.casefold)
    stats = defaultdict(Counter)
    totals = defaultdict(Counter)
    with gzip.open(run/"games.jsonl.gz", "rt", encoding="utf8") as f:
        for line in f:
            r=json.loads(line); v=r["variant"]; outcome=r["outcome"]
            totals[v][outcome]+=1
            if outcome not in ("win","loss","draw"): continue
            w=int(outcome=="win")
            for n in decks[v]:
                stats[v,n]["overall_n"]+=1
                stats[v,n]["overall_w"]+=w
            for n, access, played in r.get("cards", []):
                if n not in decks[v]: raise ValueError("Card outside version: "+n)
                st=stats[v,n]
                if played is not None:
                    st["played_n"]+=1; st["played_w"]+=w
                if access and access["origin"] in ("opening","normal","extra"):
                    st["drawn_n"]+=1; st["drawn_w"]+=w
                    if access["turn"]<=4:
                        st["t4_n"]+=1; st["t4_w"]+=w
    rows=[]
    for v in versions:
        i=v["id"]
        for n in names:
            st=stats[i,n]
            row=dict(version=i,card=n,category=category(n),in_deck=n in decks[i])
            for metric in ("overall","drawn","played","t4"):
                count=st[metric+"_n"]; wins=st[metric+"_w"]
                row[metric+"_n"]=count
                row[metric+"_wr"]=round(100*wins/count,2) if count else None
            rows.append(row)
    out=run/"report";out.mkdir(exist_ok=True)
    with (out/"cards.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(bracket="B4",games_per_version=manifest["games_per_version"],
                 versions=versions,results=manifest["results"],
                 totals={str(k):dict(v) for k,v in totals.items()},
                 run_sha256=manifest["run_sha256"],method="Adjacent paired seeds; limits excluded per pair")
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    lines=["# Aragorn B4 — Spellseeker branch through Imperial Recruiter","",
           "Each version is compared with the immediately preceding version using matched seeds.",
           "V0 retains Bloom Tender and replaces Heronblade Elite with Spellseeker. Its 300 games were reused from the target screen.","",
           "| Version | Change | Wins / valid | WR | Adjacent Δ pp | Paired 95% interval |",
           "|---|---|---:|---:|---:|---:|"]
    for v,res in zip(versions,manifest["results"]):
        t=totals[v["id"]]; valid=sum(t[k] for k in ("win","loss","draw"))
        step=v["step"]; label=(step["out"]+" → "+step["in_"]) if step else "Heronblade Elite → Spellseeker; Aura Shards → Jeska’s Will"
        p=res.get("adjacent")
        delta=f'{p["delta_pp"]:+.2f}' if p else "—"
        ci=f'[{p["lo"]:+.2f}, {p["hi"]:+.2f}]' if p else "—"
        lines.append(f'| V{v["id"]} | {label} | {t["win"]}/{valid} | {100*t["win"]/valid:.2f}% | {delta} | {ci} |')
    lines+=["","Intervals are approximate paired intervals without multiplicity adjustment. "
            "Each step is conditional on all earlier swaps. Limits are excluded from paired comparisons. "
            "Bloom Tender remains in all versions. No automatic deck edits were made. Deferred cards and lands were not tested.",
            "","[Interactive report](report.html) · [All card metrics](cards.csv) · [Summary](summary.json)"]
    (out/"analysis.md").write_text("\n".join(lines)+"\n")
    esc=html.escape
    table="".join("<tr>"+ "".join(f"<td>{esc(c.strip())}</td>" for c in line.strip("|").split("|"))+"</tr>"
                  for line in lines[4:] if line.startswith("|") and not line.startswith("|---"))
    payload=json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Aragorn Spellseeker follow-up</title><style>
body{font:15px system-ui;color:#193044;background:#f5f7fa;margin:24px}table{border-collapse:collapse;background:white;width:100%}
td,th{padding:8px;border-bottom:1px solid #d5dee6;text-align:left}th{background:#dbe6ef;cursor:pointer;position:sticky;top:0}
.wrap{max-height:70vh;overflow:auto}select,input{padding:8px;margin:6px}.Land{background:#e9e4d8}.Creature{background:#e4f1e5}
.Mana\\/Ramp{background:#fff0d5}.Interaction\\/Protection{background:#e3eafb}.Utility{background:#f3e7f7}</style>
<h1>Aragorn B4 · Spellseeker follow-up</h1><table>TABLE</table>
<p>Each step uses the previous version as reference. Intervals are unadjusted. No land change was tested.</p>
<p><a href="cards.csv">All card metrics</a> · <a href="summary.json">Summary</a> · <a href="analysis.md">Analysis</a></p>
<h2>Combined card results</h2><select id="version"></select><input id="q" placeholder="Filter card name">
<div class="wrap"><table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table></div>
<script>const rows=DATA, keys=['card','category','in_deck','overall_wr','drawn_n','drawn_wr','played_n','played_wr','t4_n','t4_wr'];
const labels=['Card','Package','In deck','Overall %','Draw N','Draw %','Play N','Play %','T4 N','T4 %'];
let col=0,dir=1;const v=document.querySelector('#version'),q=document.querySelector('#q');
for(let i=0;i<4;i++)v.add(new Option('V'+i,i));
keys.forEach((k,i)=>{let th=document.createElement('th');th.textContent=labels[i];th.onclick=()=>{dir=col===i?-dir:1;col=i;draw()};document.querySelector('#head').append(th)});
function draw(){let a=rows.filter(r=>r.version===+v.value&&r.card.toLowerCase().includes(q.value.toLowerCase())).sort((a,b)=>{let x=a[keys[col]],y=b[keys[col]];return dir*(typeof x==='number'&&typeof y==='number'?x-y:String(x??'').localeCompare(String(y??'')))});
let body=document.querySelector('#body');body.replaceChildren();for(let r of a){let tr=document.createElement('tr');tr.className=r.category;for(let k of keys){let td=document.createElement('td');td.textContent=r[k]===null?'—':String(r[k]);tr.append(td)}body.append(tr)}}
v.onchange=q.oninput=draw;draw();</script></html>"""
    (out/"report.html").write_text(page.replace("TABLE",table).replace("DATA",payload))
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run",type=Path)
    print(report(p.parse_args().run))
