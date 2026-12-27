"""Render the chat-authored pre-test review of the B4 Uncertain pool."""
import argparse,csv,html,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--ratings',type=Path,required=True);p.add_argument('--decisions',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 ratings=json.loads(a.ratings.read_text());d=json.loads(a.decisions.read_text())
 groups={o:[r for r in ratings if r['origin']==o and r['tag']=='Uncertain'] for o in ('Main','Testboard')}
 a.out.mkdir(parents=True,exist_ok=False);rows=[]
 for origin,rs in groups.items():
  for i,r in enumerate(rs,1):
   action=('Keep in main' if i in d['main_keep_indices'] else 'Test out') if origin=='Main' else ('Priority in' if i in d['side_priority_indices'] else 'Test in')
   rows.append(dict(card=r['card'],origin=origin,action=action,reason=d['notes'].get(r['card'],r['reason']),
    **{m+'_'+k:r['metrics'][m][k] for m in ('drawn','played','t4') for k in ('wr','n')}))
 with (a.out/'review.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (a.out/'decisions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 e=lambda x:html.escape(str(x))
 headers=['Card','Origin','Recommendation','Drawn WR / N','Played WR / N','T4 WR / N','Assessment']
 body=''
 for r in rows:
  metrics=[f"{r[m+'_wr']:.1f}% / {r[m+'_n']}" if r[m+'_wr'] is not None else '' for m in ('drawn','played','t4')]
  body+='<tr>'+''.join('<td>'+e(v)+'</td>' for v in [r['card'],r['origin'],r['action'],*metrics,r['reason']])+'</tr>'
 page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn uncertain review</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:15px system-ui;margin:24px;width:max-content;min-width:900px}table{border-collapse:collapse}th,td{border:1px solid #bbc;padding:6px 10px;white-space:nowrap}th{cursor:pointer;background:#263849;color:white}p{max-width:1050px}</style>
<h1>Aragorn · Uncertain review before constrained swaps</h1>
<p>Chat assessment of all uncertain cards using the prior B4 cohort. Keep in main means temporary protection from removal. Priority in cards remain in the test pool even if their current results are mixed. All test-in cards remain traceable. No deck changes are approved.</p>
<p><a href="review.csv">CSV</a> · <a href="decisions.json">JSON</a> · <a href="https://schmidmerlin.github.io/MTG-Decktester/reports/aragorn/2026-12-27-b4-integrated/report.html">Source report</a></p>
<label>Search <input id="q"></label><table><thead><tr>'''+''.join('<th>'+e(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+body+'''</tbody></table>
<script>const t=document.querySelector('tbody');let last=-1,asc=true;document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{asc=last===i?!asc:true;last=i;let a=[...t.rows];a.sort((x,y)=>x.cells[i].innerText.localeCompare(y.cells[i].innerText,undefined,{numeric:true})*(asc?1:-1));a.forEach(r=>t.append(r))});document.querySelector('#q').oninput=e=>{for(const r of t.rows)r.hidden=!r.innerText.toLowerCase().includes(e.target.value.toLowerCase())};</script></html>'''
 (a.out/'report.html').write_text(page)
if __name__=='__main__':main()
