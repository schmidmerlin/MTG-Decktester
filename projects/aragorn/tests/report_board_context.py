"""Render fixed-deck board context results. Limits are excluded from WR."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def interval(w, n):
    if not n:
        return None, None, None
    p = w/n
    z = 1.95996398454
    d = 1+z*z/n
    mid = (p+z*z/(2*n))/d
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*p, 100*(mid-half), 100*(mid+half)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    a=p.parse_args()
    run=json.loads((a.run/"run.json").read_text())
    if run["status"]!="finished":
        raise SystemExit("Run is incomplete")
    mainboard=run["mainboard"]
    commander=run["settings"]["commander"]
    text=(ROOT/"projects/aragorn/deck.txt").read_text()
    side=[x[2:] for x in text.split("[Testboard]")[1].split("[Excluded]")[0].splitlines() if x.startswith("1 ")]
    names=[commander,*mainboard,*side]
    stats=defaultdict(Counter)
    outcomes=defaultdict(Counter)
    detail=defaultdict(Counter)
    focus=run["settings"]["focus"]
    with gzip.open(a.run/"games.jsonl.gz","rt",encoding="utf8") as f:
        for line in f:
            r=json.loads(line)
            b=r["bracket"]
            o=r["outcome"]
            outcomes[b][o]+=1
            if o not in ("win","loss","draw"):
                continue
            w=int(o=="win")
            for n,c in r["cards"].items():
                ac=c.get("access")
                metrics=[]
                if c.get("played") is not None:
                    metrics.append("played")
                if ac and ac["origin"] in ("opening","normal","extra"):
                    metrics.append("drawn")
                    if ac["turn"]<=4:
                        metrics.append("t4")
                elif ac and ac["origin"]=="tutor":
                    metrics.append("tutored")
                for m in metrics:
                    stats[b,n,m]["n"]+=1
                    stats[b,n,m]["w"]+=w
            seen=set()
            def count(key):
                if key not in seen:
                    seen.add(key)
                    detail[b,key]["n"]+=1
                    detail[b,key]["w"]+=w
            for n in focus:
                if r["cards"].get(n,{}).get("played") is not None:
                    count(("played",n,""))
            for e in r["focus"]:
                if e["event"]=="pay":
                    for s in e["sources"]:
                        count(("mana_source",s["name"],"".join(s["output"])))
                    continue
                n=e.get("card")
                if e["event"]=="cast":
                    for other in set(e["board"]) & set(focus) - {n}:
                        count(("cast_with",n,other))
                if e["event"]=="remove":
                    count(("removed",n,str(e.get("mode"))+" / "+str(e.get("cause"))))
    rows=[]
    for b in sorted(outcomes):
        for n in names:
            row=dict(bracket=b,card=n,zone="Commander" if n==commander else "Main" if n in mainboard else "Testboard")
            for m in ("drawn","played","t4","tutored"):
                c=stats[b,n,m]
                wr,lo,hi=interval(c["w"],c["n"])
                row.update({m+"_n":c["n"],m+"_wins":c["w"],m+"_wr":wr,m+"_lo":lo,m+"_hi":hi})
            rows.append(row)
    for b in sorted(outcomes):
        for m in ("drawn","played","t4"):
            eligible=[r for r in rows if r["bracket"]==b and r[m+"_n"]>=20]
            for r in eligible:
                score=r[m+"_wins"]/r[m+"_n"]
                r[m+"_rank"]=1+sum(q[m+"_wins"]/q[m+"_n"]>score for q in eligible)
    for r in rows:
        ranks=[r.get(m+"_rank") for m in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(x is not None for x in ranks) else None
    out=a.run/"report"
    out.mkdir(exist_ok=False)
    with (out/"cards.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
    context=[dict(bracket=b,event=k[0],card=k[1],context=k[2],n=v["n"],wins=v["w"],
                  wr=100*v["w"]/v["n"]) for (b,k),v in sorted(detail.items())]
    with (out/"context.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=["bracket","event","card","context","n","wins","wr"])
        w.writeheader()
        w.writerows(context)
    summary=dict(outcomes=outcomes,coverage=run["coverage"],undercovered=run["undercovered"],
                 settings=run["settings"],model_sha256={b:m["model_sha256"] for b,m in run["models"].items()})
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    payload=json.dumps(rows,ensure_ascii=False).replace("<","\\u003c")
    ctx=json.dumps(context,ensure_ascii=False).replace("<","\\u003c")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Aragorn Board Context Review</title><style>
body{font:15px system-ui;margin:24px;color:#172333;background:#f8fafc}table{border-collapse:collapse;width:100%;background:white}
th,td{padding:8px;border-bottom:1px solid #d7dee6;text-align:left}th{cursor:pointer;background:#e0e9f1;position:sticky;top:0}
tr:nth-child(even){background:#f1f5f9}button,input,select{padding:8px;margin:4px} .wrap{overflow:auto}small{color:#43546a}
</style><h1>Aragorn Board Context Review</h1>
<p>Unchanged mainboard. WR is conditional on observation. Technical limits are excluded. T4 means naturally accessed by own turn 4. Direct tutors are separate.</p>
<p id="counts"></p><p><a href="cards.csv">Cards CSV</a> · <a href="context.csv">Context CSV</a> · <a href="summary.json">Summary</a></p>
<label>Bracket <select id="br"><option>B3</option><option>B4</option></select></label>
<input id="search" placeholder="Find card"><div class="wrap"><table id="tbl"></table></div>
<h2>Observed context</h2><p>Counts are games with the event, at most once per key. Co-presence is descriptive. Removal and payment observations cover instrumented paths only.</p>
<div class="wrap"><table id="context"></table></div>
<script>
const rows=ROWS, context=CONTEXT, br=document.querySelector('#br'), search=document.querySelector('#search');
let key='card',dir=1;
function cell(r,k){if(k.endsWith('_wr'))return r[k]==null?'—':r[k].toFixed(1)+'%';return r[k]??'—'}
function table(el,keys,labels,data,sort){el.replaceChildren();let head=el.createTHead().insertRow();
keys.forEach((k,i)=>{let th=document.createElement('th');th.textContent=labels[i];if(sort)th.onclick=()=>{dir=key===k?-dir:1;key=k;render()};head.append(th)});
let body=el.createTBody();for(let r of data){let tr=body.insertRow();keys.forEach(k=>tr.insertCell().textContent=cell(r,k))}}
function render(){let keys=['card','zone','drawn_wr','drawn_n','played_wr','played_n','t4_wr','t4_n','rank_sum'];
let data=rows.filter(r=>r.bracket===br.value&&r.card.toLowerCase().includes(search.value.toLowerCase()));
data.sort((a,b)=>a[key]==null?1:b[key]==null?-1:dir*(typeof a[key]==='string'?a[key].localeCompare(b[key]):a[key]-b[key]));
table(document.querySelector('#tbl'),keys,['Card','Zone','Drawn WR','N','Played WR','N','T4 WR','N','Rank sum'],data,true);
table(document.querySelector('#context'),['event','card','context','n','wins','wr'],['Event','Card','Context','N','Wins','WR %'],context.filter(r=>r.bracket===br.value).map(r=>({...r,wr:+r.wr.toFixed(1)})),false)}
br.onchange=search.oninput=render;render();
</script>""".replace("ROWS",payload).replace("CONTEXT",ctx)
    counts=" | ".join(f"{b}: {dict(c)}" for b,c in sorted(outcomes.items()))
    page=page.replace('<p id="counts"></p>',"<p>"+html.escape(counts)+"</p>")
    (out/"report.html").write_text(page,encoding="utf8")
    for b,c in sorted(outcomes.items()):
        print(b,dict(c),"WR",round(100*c["win"]/sum(c[k] for k in ("win","loss","draw")),2))


if __name__=="__main__":
    main()
