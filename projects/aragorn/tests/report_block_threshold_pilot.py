"""Build a static, sortable report from a completed block-threshold pilot."""
import argparse,csv,html,json,statistics
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 p.add_argument('run',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=False)
 rows=json.loads((a.run/'summary.json').read_text());data={}
 for row in rows:
  t=str(row['threshold']);folder=a.run/t
  cards=list(csv.DictReader((folder/'cards.csv').open()))
  data[t]=cards
  (a.out/t).mkdir()
  for f in ('cards.csv','blocks.json','selection.json','summary.json','games.jsonl.gz'):
   import shutil
   shutil.copy2(folder/f,a.out/t/f)
  side=[c for c in cards if c['origin']=='Testboard']
  row['seen']=sum(int(c['drawn_n'])>0 for c in side)
  row['median_drawn']=statistics.median(int(c['drawn_n']) for c in side)
  row['median_t4']=statistics.median(int(c['t4_n']) for c in side)
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2))
 def e(x):return html.escape(str(x),quote=True)
 headers=['Target','Blocks','Mean games/block','Mean draws/block/card','Cards seen','Median Drawn N','Median T4 N','100/40 met','Main never removed']
 summary=''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in [r['threshold'],r['blocks'],round(r['mean_block_games'],1),round(r['mean_achieved_drawn'],2),r['seen'],r['median_drawn'],r['median_t4'],r['coverage_100_40'],r['main_never_removed']])+'</tr>' for r in rows)
 payload=json.dumps(data,ensure_ascii=False).replace('<','\\u003c')
 page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn block threshold pilot</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:15px system-ui;margin:24px;width:max-content;min-width:900px;color:#17202a}table{border-collapse:collapse}th,td{padding:6px 10px;border:1px solid #bbb;white-space:nowrap}th{background:#263849;color:white;cursor:pointer}p{max-width:1050px}select,input{font:inherit;padding:5px}</style>
<h1>Aragorn · B4 block threshold pilot</h1>
<p>Four thresholds, 1,200 attempted games each. Ten random swaps per block, preserving land count. Reset the original deck after the mean number of natural draws per added card reaches the target. Batches of eight games can overshoot. The last block can end at the budget limit. No GC count limit.</p>
<table><thead><tr>'''+''.join('<th>'+e(x)+'</th>' for x in headers)+'''</tr></thead><tbody>'''+summary+'''</tbody></table>
<h2>Interpretation</h2><p>Short blocks cover more combinations at equal game budget. These small pilots do not reach the 100/40 targets for most cards. Split-half correlations in the JSON use alternating blocks and at least 10 observations per half. Few cards qualify, especially for T4 and Played. They cannot establish a best threshold. Four is a practical starting point to validate at a larger budget; two increases diversity at the cost of batch overshoot. Sixteen leaves more cards untested. No deck changes follow from this pilot.</p>
<p><a href="summary.json">Full summary and split-half diagnostics</a> · <a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-rotating-exploratory/report.html">Previous rotating B4 report</a></p>
<h2>All card results</h2><label>Threshold <select id="threshold">'''+''.join('<option>'+e(t)+'</option>' for t in data)+'''</select></label> <label>Search <input id="search"></label>
<p id="links"></p><table id="cards"><thead><tr>'''+''.join('<th>'+e(x)+'</th>' for x in ['Card','Origin','Drawn N','Drawn WR','Played N','Played WR','T4 N','T4 WR'])+'''</tr></thead><tbody></tbody></table>
<script>const data='''+payload+''';const sel=document.querySelector('#threshold'),q=document.querySelector('#search'),body=document.querySelector('#cards tbody');let col=0,asc=true;
function render(){let rows=data[sel.value].filter(r=>r.card.toLowerCase().includes(q.value.toLowerCase())).map(r=>[r.card,r.origin,r.drawn_n,r.drawn_wr,r.played_n,r.played_wr,r.t4_n,r.t4_wr]);rows.sort((a,b)=>{let x=a[col],y=b[col];if(x===''||y==='')return x===''?1:-1;return (col>=2?Number(x)-Number(y):x.localeCompare(y))*(asc?1:-1)});body.replaceChildren();for(let r of rows){let tr=body.insertRow();tr.style.background=r[1]==='Testboard'?'#dce9f4':'#f4f1e8';r.forEach((v,i)=>{tr.insertCell().textContent=i>=3&&i%2===1&&v!==''?Number(v).toFixed(1)+'%':v})}document.querySelector('#links').innerHTML=['cards.csv','blocks.json','selection.json'].map(f=>'<a href="'+sel.value+'/'+f+'">'+f+'</a>').join(' · ')}
document.querySelectorAll('#cards th').forEach((h,i)=>h.onclick=()=>{asc=col===i?!asc:true;col=i;render()});sel.onchange=render;q.oninput=render;render();</script></html>'''
 (a.out/'report.html').write_text(page,encoding='utf8')
if __name__=='__main__':main()
