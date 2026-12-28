"""Render the exploratory B4 package results without external dependencies."""
import argparse
import csv
import html
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    a=p.parse_args()
    d=a.run/"analysis"
    def read(name):
        with (d/name).open(encoding="utf8",newline="") as f:
            return list(csv.DictReader(f))
    data=dict(groups=read("group_support.csv"), interactions=read("interactions.csv")[:300],
              general=read("general.csv"), conflicts=read("group_conflicts.csv")[:200],
              replication=read("replication.csv")[:300])
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Aragorn B4 Package Discovery</title><style>
body{font:15px system-ui;color:#19283a;background:#f5f7fa;margin:24px}table{border-collapse:collapse;background:white;width:100%}
th,td{padding:8px;border-bottom:1px solid #d6dee7;text-align:left}th{cursor:pointer;background:#dce6ef;position:sticky;top:0}
input,select{padding:8px;margin:4px}.wrap{overflow:auto;max-height:75vh}p{max-width:850px}.note{background:#e4edf5;padding:12px}
</style><h1>Aragorn B4 Package Discovery</h1>
<p class="note">5,000 games, 4,994 valid, 1,117 wins. Exploratory associations only. The independent extension reproduced the signs of 9 of the 20 strongest initial directed relationships. Groups are candidates, not confirmed synergies.</p>
<p>Scores are regularised log-odds associations adjusted for observed board counts and timing. A negative score can reflect selection or model bias. Group context counts include the cast card and the other cards on the board at that cast.</p>
<p>Complete tables: <a href="group_support.csv">groups</a> · <a href="interactions.csv">interactions</a> · <a href="replication.csv">replication</a> · <a href="group_conflicts.csv">conflicts</a> · <a href="general.csv">general</a>. The interactive view shows the first 300 relationships and 200 conflicts.</p>
<select id="view"><option value="groups">Candidate groups</option><option value="interactions">Directed relationships</option><option value="replication">Independent replication</option><option value="conflicts">Cross-group negative links</option><option value="general">Creature-count associations</option></select>
<input id="q" placeholder="Search cards"><div class="wrap"><table id="table"></table></div>
<script>
const data=DATA, columns={
groups:['cards','score','context_games','wins','wr'],
interactions:['card','permanent','present_n','absent_n','log_odds','split0','split1','sign_stable'],
replication:['card','permanent','initial_n','extension_n','initial','extension','same_sign'],
conflicts:['group_a','group_b','known_links','negative_links','mean_weight'],
general:['card','creature_log_odds_per_3','split0','split1']};
let sortKey='',direction=1;
const view=document.querySelector('#view'),q=document.querySelector('#q'),table=document.querySelector('#table');
function render(){let v=view.value, cols=columns[v], rows=data[v].filter(r=>Object.values(r).join(' ').toLowerCase().includes(q.value.toLowerCase()));
if(sortKey)rows.sort((a,b)=>{let x=a[sortKey],y=b[sortKey];return direction*(x!==''&&y!==''&&isFinite(x)&&isFinite(y)?+x-+y:String(x).localeCompare(String(y)))});
table.replaceChildren();let h=table.createTHead().insertRow();cols.forEach(k=>{let c=document.createElement('th');c.textContent=k;c.onclick=()=>{direction=sortKey===k?-direction:1;sortKey=k;render()};h.append(c)});
let body=table.createTBody();for(let r of rows){let tr=body.insertRow();cols.forEach(k=>{let v=r[k];tr.insertCell().textContent=v===''?'—':k==='wr'?(+v*100).toFixed(1)+'%':v!==''&&isFinite(v)&&String(v).includes('.')?(+v).toFixed(3):v})}}
view.onchange=()=>{sortKey='';render()};q.oninput=render;render();
</script></html>""".replace("DATA",payload)
    (d/"report.html").write_text(page,encoding="utf8")


if __name__=="__main__":
    main()
