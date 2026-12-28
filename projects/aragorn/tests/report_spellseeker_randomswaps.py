"""Summarise random swaps without treating repeated seeds as independent."""
import argparse
import csv
import gzip
import json
import math
import statistics
from collections import Counter,defaultdict
from pathlib import Path

import run_spellseeker_randomswaps as run
from run_gc_all_slots import paired
from report_randomswap import category

MODES=("reference","neutral","plus_land")

def report(path):
    m=json.loads((path/"run.json").read_text())
    if m["status"]!="finished":raise ValueError("Run incomplete")
    run.setup()
    original=set(run.adapter.base.engine.original_main)
    cmd="Aragorn, the Uniter"
    versions={v["id"]:v for v in m["versions"]}
    decks={i:(original-set(v["removed"]))|set(v["added"])|{cmd} for i,v in versions.items()}
    names=sorted(set.union(*decks.values()),key=str.casefold)
    stats=defaultdict(Counter);totals=defaultdict(Counter); outcomes=defaultdict(dict)
    for line in gzip.open(path/"games.jsonl.gz","rt",encoding="utf8"):
        r=json.loads(line);v=r["variant"];mode=versions[v]["mode"];o=r["outcome"]
        totals[mode][o]+=1;outcomes[v][r["seed"]]=o
        if o not in run.VALID:continue
        win=int(o=="win")
        for n in decks[v]:
            stats[mode,n]["overall_n"]+=1;stats[mode,n]["overall_w"]+=win
        for n,a,played in r.get("cards",[]):
            if n not in decks[v]:raise ValueError(n)
            s=stats[mode,n]
            if played is not None:s["played_n"]+=1;s["played_w"]+=win
            if a and a["origin"] in ("opening","normal","extra"):
                s["drawn_n"]+=1;s["drawn_w"]+=win
                if a["turn"]<=4:s["t4_n"]+=1;s["t4_w"]+=win
    def contrast(pairs):
        # Equal weight per seed, clustering all sampled decks within that seed.
        diffs=defaultdict(list)
        for a,b in pairs:
            for seed in outcomes[a].keys() & outcomes[b].keys():
                x,y=outcomes[a][seed],outcomes[b][seed]
                if x in run.VALID and y in run.VALID:diffs[seed].append(int(x=="win")-int(y=="win"))
        vals=[statistics.mean(x) for x in diffs.values()]
        mean=statistics.mean(vals)
        se=statistics.stdev(vals)/math.sqrt(len(vals)) if len(vals)>1 else 0
        return dict(seed_clusters=len(vals),valid_pairs=sum(map(len,diffs.values())),
                    delta_pp=100*mean,lo=100*(mean-1.96*se),hi=100*(mean+1.96*se))
    blocks=[]
    for b in range(run.COUNT):
        n,p=1+2*b,2+2*b
        def pair(a,b):
            return paired((outcomes[a][s],outcomes[b][s]) for s in outcomes[b])
        blocks.append(dict(block=b,neutral=n,plus_land=p,
                           neutral_vs_reference=pair(n,0),land_vs_neutral=pair(p,n),
                           plus_vs_reference=pair(p,0)))
    contrasts=dict(neutral_vs_reference=contrast([(1+2*b,0) for b in range(run.COUNT)]),
                   land_vs_neutral=contrast([(2+2*b,1+2*b) for b in range(run.COUNT)]),
                   plus_vs_reference=contrast([(2+2*b,0) for b in range(run.COUNT)]))
    rows=[]
    for mode in MODES:
        for n in names:
            s=stats[mode,n];r=dict(mode=mode,card=n,category=category(n))
            for metric in ("overall","drawn","played","t4"):
                count=s[metric+"_n"];r[metric+"_n"]=count
                r[metric+"_wr"]=round(100*s[metric+"_w"]/count,2) if count else None
            rows.append(r)
    out=path/"report";out.mkdir(exist_ok=True)
    with (out/"cards.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(totals={k:dict(v) for k,v in totals.items()},contrasts=contrasts,blocks=blocks,
        candidates=m["candidates"],run_sha256=m["run_sha256"],
        method="16 uniform four-swap blocks; paired extra land replaces one additional random nonland. Intervals cluster by shared seed and condition on sampled decks.")
    (out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    base=set(m["reference_deck"])
    compositions={str(i):dict(mode=v["mode"],block=v["block"],
                    removed=sorted(base-(decks[i]-{cmd})),
                    added=sorted((decks[i]-{cmd})-base),
                    lands=v["lands"]) for i,v in versions.items()}
    (out/"versions.json").write_text(json.dumps(compositions,ensure_ascii=False,indent=2)+"\n")
    lines=["# Aragorn B4 — Spellseeker random swaps","",
      "Reference retains Bloom Tender and Kinnan, with Jeska’s Will for Aura Shards and Spellseeker for Heronblade Elite.",
      "Sixteen random four-swap blocks preserve land count. Each has a paired version replacing one additional random nonland with a remaining land.",
      "All mainboard slots except the commander can be selected. The saved candidate pool is used.","",
      "| Arm | Wins / valid | WR |","|---|---:|---:|"]
    for mode in MODES:
        t=totals[mode];n=sum(t[k] for k in run.VALID)
        lines.append(f'| {mode} | {t["win"]}/{n} | {100*t["win"]/n:.2f}% |')
    lines+=["","| Paired contrast | Δ pp | 95% interval | Valid pairs |","|---|---:|---:|---:|"]
    for key,c in contrasts.items():
        lines.append(f'| {key} | {c["delta_pp"]:+.2f} | [{c["lo"]:+.2f}, {c["hi"]:+.2f}] | {c["valid_pairs"]} |')
    lines+=["","Intervals cluster by the 300 shared seeds and condition on the 16 sampled deck pairs. "
      "Card-level rates reflect overlapping multi-swaps and cannot isolate individual effects. "
      "The +1-land contrast also removes an additional random nonland.","",
      "[Interactive report](report.html) · [Card metrics](cards.csv) · [Summary and blocks](summary.json) · [Deck versions](versions.json)"]
    (out/"analysis.md").write_text("\n".join(lines)+"\n")
    import html
    payload=json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Aragorn random swaps</title><style>body{font:15px system-ui;margin:24px;color:#193044;background:#f5f7fa}
table{border-collapse:collapse;width:100%;background:white}td,th{padding:8px;text-align:left;border-bottom:1px solid #d6dee7}
th{cursor:pointer;background:#dbe6ef;position:sticky;top:0}.wrap{max-height:70vh;overflow:auto}input,select{padding:8px}</style>
<h1>Aragorn B4 · Random swaps</h1><p>Reference, land-neutral swaps and +1-land swaps. Card rates are descriptive across overlapping decks.</p>
<p><a href="analysis.md">Analysis</a> · <a href="summary.json">Paired comparisons</a> · <a href="cards.csv">All card metrics</a> · <a href="versions.json">Deck versions</a></p>
<pre>SUMMARY</pre><h2>Combined card results</h2><select id="mode"><option>reference</option><option>neutral</option><option>plus_land</option></select>
<input id="q" placeholder="Filter card name"><div class="wrap"><table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table></div>
<script>const rows=DATA,keys=['card','category','overall_n','overall_wr','drawn_n','drawn_wr','played_n','played_wr','t4_n','t4_wr'],
labels=['Card','Package','Games','Overall %','Draw N','Draw %','Play N','Play %','T4 N','T4 %'];
let col=0,dir=1;const mode=document.querySelector('#mode'),q=document.querySelector('#q');
keys.forEach((k,i)=>{let th=document.createElement('th');th.textContent=labels[i];th.onclick=()=>{dir=col===i?-dir:1;col=i;draw()};document.querySelector('#head').append(th)});
function draw(){let a=rows.filter(r=>r.mode===mode.value&&r.card.toLowerCase().includes(q.value.toLowerCase())).sort((a,b)=>{let x=a[keys[col]],y=b[keys[col]];return dir*(typeof x==='number'&&typeof y==='number'?x-y:String(x??'').localeCompare(String(y??'')))});let body=document.querySelector('#body');body.replaceChildren();for(let r of a){let tr=document.createElement('tr');for(let k of keys){let td=document.createElement('td');td.textContent=r[k]??'—';tr.append(td)}body.append(tr)}}
mode.onchange=q.oninput=draw;draw();</script></html>"""
    (out/"report.html").write_text(page.replace("SUMMARY",html.escape("\n".join(lines[5:16]))).replace("DATA",payload))
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run",type=Path);print(report(p.parse_args().run))
