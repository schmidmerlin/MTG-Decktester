import csv,json,math,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from render_report_shell import render_run
p=ROOT/'projects/zurgo/results/2026-12-30-b4-card-screen-n300'
cfg=json.loads((p/'run.json').read_text())
data=json.loads((ROOT/'projects/zurgo/cards.json').read_text())
data.update(json.loads((ROOT/'projects/zurgo/sideboard_cards.json').read_text()))
stats={}; total=Counter()
for line in (ROOT.parent/'zurgo-study/card-screen-n300-exile/games.jsonl').open():
 g=json.loads(line);total['n']+=1;total['wins']+=g['outcome']=='win'
 deck=set(cfg['deck'])-{g['outgoing']}|{g['incoming']}
 for n in deck:
  s=stats.setdefault(n,Counter());s['overall_n']+=1;s['overall_wins']+=g['outcome']=='win'
  for k in ('drawn','played','t4'):
   if n in g[k]:s[k+'_n']+=1;s[k+'_wins']+=g['outcome']=='win'
names=list(dict.fromkeys(cfg['deck']+cfg['incoming']))
rows=[]
for n in names:
 s=stats.get(n,Counter());typ=data.get(n,{}).get('type_line','').split(' // ')[0]
 cat='Land' if 'Land' in typ else 'Creature' if 'Creature' in typ else 'Interaction/Protection' if 'Instant' in typ else 'Utility'
 r=dict(bracket='B4',card=n,origin='Main' if n in cfg['deck'] else 'Testboard',category=cat)
 for k in ('overall','drawn','played','t4'):
  N=s[k+'_n'];w=s[k+'_wins'];q=w/N if N else 0
  r[k+'_n']=N;r[k+'_wins']=w;r[k+'_wr']=100*q if N else ''
  if k!='overall':
   z=1.96;den=1+z*z/N if N else 1
   mid=(q+z*z/(2*N))/den if N else 0
   h=z*math.sqrt(q*(1-q)/N+z*z/(4*N*N))/den if N else 0
   r[k+'_lo']=100*(mid-h) if N else '';r[k+'_hi']=100*(mid+h) if N else '';r[k+'_rank']=''
 rows.append(r)
for k in ('drawn','played','t4'):
 for r in rows:
  if r[k+'_n']>=20:r[k+'_rank']=1+sum(x[k+'_n']>=20 and x[k+'_wr']>r[k+'_wr']+1e-9 for x in rows)
for r in rows:
 ranks=[r[k+'_rank'] for k in ('drawn','played','t4')]
 r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
with (p/'cards.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(p/'summary.json').write_text(json.dumps(dict(report_title='Zurgo · B4 · N300 per card',description='16 incoming cards, 300 valid paired games each. Balanced single swaps against 11 cuts; shared reference. Pair estimates have only about 27 games.',outcomes={'B4 valid pairs':4800}),indent=2))
(p/'analysis.md').write_text('# B4 N300 per card\n\n16 incoming cards × 300 valid pairs; 11 outgoing candidates. Each pair has approximately 27 games. Positive outgoing delta indicates an improvement from removing that card across the sampled incoming cards. See incoming.csv, outgoing.csv and pairs.csv. Shared seeds and reference make estimates dependent. Mardu commander exile policy corrected before this cohort.\n')
page=render_run(p,'B4')
links='<h2>Swap screening</h2><p><a href="incoming.csv">Incoming</a> · <a href="outgoing.csv">Outgoing</a> · <a href="pairs.csv">Individual pairs</a></p>'
(p/'report.html').write_text(page.replace('</body>',links+'</body>'))
