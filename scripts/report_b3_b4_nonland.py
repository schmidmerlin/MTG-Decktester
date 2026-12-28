"""Compare matched B3/B4 individual swaps and render a sortable report."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "archive/aragorn/results/2026-12-28-b4-all-nonland-01"
VALID = {"win", "loss", "draw"}


def read_outcomes(path):
    result = defaultdict(dict)
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            result[r["variant"]][r["seed"]] = r["outcome"]
    return result


def difference(a, b, base_a, base_b):
    # (B3 swap - B3 baseline) - (B4 swap - B4 baseline), matched by seed.
    vals = []
    for seed in base_a:
        outcomes = (a.get(seed), base_a.get(seed), b.get(seed), base_b.get(seed))
        if all(x in VALID for x in outcomes):
            x, y, z, w = (int(o == "win") for o in outcomes)
            vals.append(x-y-z+w)
    n = len(vals)
    if not n:
        return dict(contrast_n=0, difference_pp=None, difference_lo=None, difference_hi=None)
    d = sum(vals)/n
    se = math.sqrt(sum((v-d)**2 for v in vals)/(n*(n-1))) if n > 1 else 0
    return dict(contrast_n=n, difference_pp=100*d, difference_lo=100*(d-1.96*se),
                difference_hi=100*(d+1.96*se))


def write_csv(path, rows, fields=None):
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else fields)
        w.writeheader()
        w.writerows(rows)


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<title>Aragorn B3 / B4 swap comparison</title>
<style>
*{box-sizing:border-box}body{font:15px system-ui,sans-serif;color:#20242b;background:#f7f8fa;margin:24px;text-size-adjust:none;-webkit-text-size-adjust:none}
p{color:#46505d}table{border-collapse:collapse;background:white;min-width:900px}th,td{padding:8px 12px;text-align:left;border-bottom:1px solid #dce1e7;white-space:nowrap}th{background:#e9edf3;position:sticky;top:0}th button{font:inherit;font-weight:650;border:0;background:none;cursor:pointer;color:inherit}th[aria-sort=ascending] button:after{content:' ↑'}th[aria-sort=descending] button:after{content:' ↓'}tbody tr:nth-child(even){background:#f3f6fa}
input,select{font:inherit;padding:7px;margin:0 12px 12px 5px;border:1px solid #aeb7c2;border-radius:5px}.pos{color:#17613c}.neg{color:#a02727}
</style>
<h1>Aragorn · B3 / B4 swaps</h1>
<p>Same 957 variants, 300 attempted games per bracket. B3 uses the same B4 deck against B3 opponents. Limits are excluded. Positive values indicate a higher deck win rate than the unchanged list in that bracket.</p>
<label>View <select id="view"><option value="top15">Top 15 B4 swaps</option><option value="cards3">Top 10 cards · B3</option><option value="cards4">Top 10 cards · B4</option><option value="both">Positive in both</option><option value="strong">95% intervals above zero in both</option><option value="jeska">Jeska GC variants</option><option value="all">All swaps</option></select></label>
<label>Search <input id="search" type="search" placeholder="Card name"></label>
<p id="note"></p><p id="count" aria-live="polite"></p>
<table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table>
<script id="data" type="application/json">__DATA__</script>
<script>
const data=JSON.parse(document.getElementById('data').textContent);
const view=document.getElementById('view'),search=document.getElementById('search'),head=document.getElementById('head'),body=document.getElementById('body');
const cols=[['incoming','Incoming'],['outgoing','Outgoing'],['mode','Mode'],['b3_n','B3 N'],['b3_wr','B3 WR %'],['b3_delta','B3 Δ pp'],['b4_n','B4 N'],['b4_wr','B4 WR %'],['b4_delta','B4 Δ pp'],['difference_pp','B3−B4 pp']];
const cardcols=[['incoming','Card'],['mean_delta','Mean Δ pp'],['positive','Positive slots'],['slots','Tested slots'],['outgoing','Best outgoing'],['best_delta','Best Δ pp']];
let key='',dir=1,shown=[];
function render(){
 const v=view.value,card=v==='cards3'||v==='cards4';
 let rows,columns=card?cardcols:cols;
 if(card){
  const b=v==='cards3'?'b3':'b4';
  rows=data.cards[b].slice(0,10).map(r=>({...r,mean_delta:r.mean_delta,positive:r.positive,best_delta:r.best_delta}));
 }else if(v==='top15')rows=data.rows.filter(r=>r.b4_rank<=15);
 else if(v==='both')rows=data.rows.filter(r=>r.b3_delta>0&&r.b4_delta>0);
 else if(v==='strong')rows=data.rows.filter(r=>r.b3_lo>0&&r.b4_lo>0);
 else if(v==='jeska')rows=data.rows.filter(r=>r.incoming==="Jeska's Will");
 else rows=data.rows.slice();
 const q=search.value.trim().toLowerCase();
 rows=rows.filter(r=>!q||[r.incoming,r.outgoing].some(x=>String(x||'').toLowerCase().includes(q)));
 if(key&&!columns.some(c=>c[0]===key))key='';
 if(key)rows.sort((a,b)=>dir*(typeof a[key]==='number'?a[key]-b[key]:String(a[key]).localeCompare(String(b[key]))));
 head.replaceChildren();body.replaceChildren();
 for(const [k,label] of columns){
  const th=document.createElement('th'),b=document.createElement('button');th.scope='col';b.textContent=label;
  th.setAttribute('aria-sort',key===k?(dir===1?'ascending':'descending'):'none');
  b.onclick=()=>{dir=key===k?-dir:1;key=k;render()};th.append(b);head.append(th);
 }
 const frag=document.createDocumentFragment();
 for(const r of rows){const tr=document.createElement('tr');for(const [k] of columns){
  const td=document.createElement('td'),x=r[k];td.textContent=x==null?'—':typeof x==='number'&&!['b3_n','b4_n','positive','slots'].includes(k)?x.toFixed(2):x;
  if(typeof x==='number'&&(/delta|difference/.test(k)))td.className=x>0?'pos':x<0?'neg':'';
  tr.append(td);
 }frag.append(tr)}body.append(frag);
 document.getElementById('count').textContent=rows.length+' rows';
 document.getElementById('note').textContent=card?'Cards ranked by mean paired deck-WR change across their tested slots. Jeska has 12 special variants; other cards have 63.':v==='top15'?'Top 15 ranked by B4 paired deck-WR improvement.':'Positive means a positive point estimate. Intervals are unadjusted for multiple comparisons.';
}
view.onchange=()=>{key='';dir=1;render()};search.oninput=render;render();
</script></html>
"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    run = p.parse_args().run.resolve()
    c3 = json.loads((run / "run.json").read_text())
    c4 = json.loads((OLD / "run.json").read_text())
    assert c3["status"] == c4["status"] == "finished"
    sel = json.loads((run / "selection.json").read_text())
    assert sel == json.loads((OLD / "selection.json").read_text())
    r3 = {r["id"]:r["paired"] for r in c3["results"]}
    r4 = {r["id"]:r["paired"] for r in c4["results"]}
    rank4 = {v["id"]:i+1 for i,v in enumerate(sorted(sel, key=lambda v:r4[v["id"]]["delta_pp"], reverse=True))}
    base3 = read_outcomes(run / "games-baseline.jsonl.gz")[-1]
    base4 = read_outcomes(OLD / "games-baseline.jsonl.gz")[-1]
    rows = []
    names = [*c3["incoming"], "Jeska's Will"]
    for i, name in enumerate(names):
        f3 = read_outcomes(run / f"games-{i:02d}.jsonl.gz")
        f4 = read_outcomes(OLD / f"games-{i:02d}.jsonl.gz")
        for v in (x for x in sel if x["incoming"] == name):
            k = v["id"]
            a,b = r3[k],r4[k]
            row = dict(id=k,incoming=name,outgoing=v["outgoing"],mode=v["mode"],lands=v["lands"],
                       b3_rank=None,b4_rank=rank4[k])
            for label,s in (("b3",a),("b4",b)):
                row.update({label+"_n":s.get("n"),label+"_wr":s.get("candidate_wr"),
                            label+"_base":s.get("reference_wr"),label+"_delta":s.get("delta_pp"),
                            label+"_lo":s.get("lo"),label+"_hi":s.get("hi")})
            row.update(difference(f3[k],f4[k],base3,base4))
            rows.append(row)
    for rank,row in enumerate(sorted(rows,key=lambda r:r["b3_delta"],reverse=True),1):
        row["b3_rank"] = rank
    rows.sort(key=lambda r:r["b4_rank"])
    cards = {}
    for label in ("b3","b4"):
        summary = []
        for name in names:
            matches = [r for r in rows if r["incoming"] == name]
            best = max(matches,key=lambda r:r[label+"_delta"])
            summary.append(dict(incoming=name,mean_delta=sum(r[label+"_delta"] for r in matches)/len(matches),
                                positive=sum(r[label+"_delta"]>0 for r in matches), slots=len(matches),
                                outgoing=best["outgoing"],best_delta=best[label+"_delta"],mode=best["mode"]))
        cards[label] = sorted(summary,key=lambda r:r["mean_delta"],reverse=True)
    report = run / "report"
    report.mkdir(exist_ok=True)
    write_csv(report / "comparison_all.csv",rows)
    both = [r for r in rows if r["b3_delta"]>0 and r["b4_delta"]>0]
    strong = [r for r in both if r["b3_lo"]>0 and r["b4_lo"]>0]
    write_csv(report / "positive_both.csv",both,list(rows[0]))
    write_csv(report / "positive_both_intervals.csv",strong,list(rows[0]))
    write_csv(report / "top15_b4.csv",rows[:15])
    for label in ("b3","b4"):
        write_csv(report / ("top10_"+label+".csv"),cards[label][:10])
    payload=json.dumps(dict(rows=rows,cards=cards),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (report / "report.html").write_text(PAGE.replace("__DATA__",payload),encoding="utf8")
    print("Both positive",len(both),"both intervals positive",len(strong))
    for label in ("b3","b4"):
        print(label,[(r["incoming"],round(r["mean_delta"],2)) for r in cards[label][:10]])


if __name__ == "__main__":
    main()
