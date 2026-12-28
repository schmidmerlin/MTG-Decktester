"""Render a standalone sortable view of positive paired swap results."""
import argparse
import csv
import json
from pathlib import Path

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<title>Aragorn B4 · Positive swaps</title>
<style>
*{box-sizing:border-box}body{font:15px system-ui,sans-serif;color:#20242b;background:#f7f8fa;margin:24px;text-size-adjust:none;-webkit-text-size-adjust:none}
h1{margin-bottom:6px}p{color:#48515c}table{border-collapse:collapse;background:white;min-width:900px}
th,td{padding:8px 12px;border-bottom:1px solid #dce1e7;text-align:left;white-space:nowrap}
th{background:#e9edf3;position:sticky;top:0}th button{font:inherit;font-weight:650;color:inherit;background:none;border:0;cursor:pointer;padding:0}
th[aria-sort=ascending] button:after{content:' ↑'}th[aria-sort=descending] button:after{content:' ↓'}
tbody tr:nth-child(even){background:#f3f6fa}.positive{color:#17613c;font-weight:650}
input,select{font:inherit;border:1px solid #aeb7c2;border-radius:5px;padding:7px;margin:0 12px 14px 5px}
</style>
<h1>Aragorn B4 · Positive swaps</h1>
<p>All swaps with a positive paired deck win-rate difference. Click any column heading to sort. Results are exploratory and intervals are unadjusted for multiple comparisons.</p>
<label>Search <input id="search" type="search" placeholder="Incoming or outgoing card"></label>
<label>Mode <select id="mode"><option value="">All modes</option><option value="individual">Individual</option><option value="jeska_only">Jeska only</option><option value="jeska_plus_land">Jeska + land</option></select></label>
<p id="count" aria-live="polite"></p>
<table><thead><tr id="head"></tr></thead><tbody id="body"></tbody></table>
<script id="data" type="application/json">__DATA__</script>
<script>
const rows=JSON.parse(document.getElementById('data').textContent);
const columns=[['incoming','Incoming'],['outgoing','Outgoing'],['mode','Mode'],['lands','Lands'],['n','N'],['swap_wr','Swap WR %'],['baseline_wr','Base WR %'],['delta_pp','Δ pp'],['lo','95% low'],['hi','95% high']];
const numeric=new Set(['lands','n','swap_wr','baseline_wr','delta_pp','lo','hi']);
const labels={individual:'Individual',jeska_only:'Jeska only',jeska_plus_land:'Jeska + land'};
let key='incoming',direction=1;
const head=document.getElementById('head'),body=document.getElementById('body'),search=document.getElementById('search'),mode=document.getElementById('mode');
for(const [k,label] of columns){
 const th=document.createElement('th'),button=document.createElement('button');
 th.scope='col';button.textContent=label;button.type='button';
 button.onclick=()=>{direction=key===k?-direction:(numeric.has(k)?-1:1);key=k;render()};
 th.append(button);head.append(th);
}
function render(){
 const q=search.value.trim().toLocaleLowerCase();
 const data=rows.filter(r=>(!mode.value||r.mode===mode.value)&&(!q||[r.incoming,r.outgoing].some(x=>x.toLocaleLowerCase().includes(q))));
 data.sort((a,b)=>{
  const d=numeric.has(key)?Number(a[key])-Number(b[key]):String(a[key]).localeCompare(String(b[key]),'en',{sensitivity:'base'});
  return direction*d || Number(b.delta_pp)-Number(a.delta_pp) || a.outgoing.localeCompare(b.outgoing);
 });
 [...head.children].forEach((th,i)=>th.setAttribute('aria-sort',columns[i][0]===key?(direction===1?'ascending':'descending'):'none'));
 const frag=document.createDocumentFragment();
 for(const r of data){
  const tr=document.createElement('tr');
  for(const [k] of columns){
   const td=document.createElement('td');
   if(k==='mode')td.textContent=labels[r[k]]||r[k];
   else if(numeric.has(k)&&!['lands','n'].includes(k))td.textContent=(k==='delta_pp'&&Number(r[k])>0?'+':'')+Number(r[k]).toFixed(2);
   else td.textContent=r[k];
   if(k==='delta_pp')td.className='positive';
   tr.append(td);
  }frag.append(tr);
 }
 body.replaceChildren(frag);
 document.getElementById('count').textContent=data.length+' of '+rows.length+' positive swaps';
}
search.addEventListener('input',render);mode.addEventListener('change',render);render();
</script></html>
"""


def main():
    p=argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("html", type=Path)
    a=p.parse_args()
    with a.csv.open(encoding="utf8", newline="") as f:
        rows=[r for r in csv.DictReader(f) if float(r["delta_pp"])>0]
    data=json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    a.html.write_text(PAGE.replace("__DATA__",data),encoding="utf8")
    print(len(rows), "positive swaps")


if __name__=="__main__":
    main()
