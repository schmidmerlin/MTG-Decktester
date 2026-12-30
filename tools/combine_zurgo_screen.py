"""Pool two compatible N300 cohorts; rank incoming cards by Drawn WR."""
import csv,json,sys,shutil
from pathlib import Path
a,b,out=map(Path,sys.argv[1:4])
x=json.loads((a/'run.json').read_text());y=json.loads((b/'run.json').read_text())
for k in ('deck','incoming','outgoing','bracket','n_per_incoming'):
 assert x[k]==y[k],k
assert x['seed']!=y['seed']
for k in x['sources']:
 assert x['sources'][k]==y['sources'].get(k),k
out.mkdir(parents=True,exist_ok=False)
x['cohort_seeds']=[x['seed'],y['seed']];x['n_per_incoming']=600
(out/'run.json').write_text(json.dumps(x,indent=2)+'\n')
with (out/'games.jsonl').open('wb') as f:
 for p in (a,b):
  with (p/'games.jsonl').open('rb') as src:shutil.copyfileobj(src,f)
from collections import defaultdict,Counter
s=defaultdict(Counter)
for line in (out/'games.jsonl').open():
 r=json.loads(line);n=r['incoming'];s[n]['n']+=1
 for k in ('drawn','played','t4'):
  if n in r[k]:
   s[n][k+'_n']+=1;s[n][k+'_wins']+=r['outcome']=='win'
assert all(v['n']==600 for v in s.values())
rows=[]
for n,v in s.items():
 r={'card':n,'deck_games':v['n']}
 for k in ('drawn','played','t4'):
  N=v[k+'_n'];r[k+'_n']=N;r[k+'_wins']=v[k+'_wins'];r[k+'_wr']=100*v[k+'_wins']/N if N else ''
 rows.append(r)
rows.sort(key=lambda r:-r['drawn_wr'])
with (out/'incoming-drawn.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
