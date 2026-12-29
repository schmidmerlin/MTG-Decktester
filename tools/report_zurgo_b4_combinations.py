"""Report 500 jointly valid paired seeds for the five-swap factorial."""
import csv,json,math
from pathlib import Path
from projects.zurgo.run_b4_combinations import SWAPS,SEED
p=Path('/tmp/zurgo-b4-combinations-20261230')
v=json.loads((p/'variants.json').read_text())
games={i:{} for i in range(32)}
for f in ('games.jsonl','extension.jsonl'):
 for l in (p/f).open():
  r=json.loads(l);games[r['variant']][r['seed']]=r['outcome']
valid={'win','loss','draw'}
common=sorted(s for s in games[0] if all(games[i].get(s) in valid for i in games))[:500]
assert len(common)==500
out=Path('projects/zurgo/results/2026-12-30-b4-combinations');out.mkdir(exist_ok=False)
rows=[]
for i in range(32):
 g=games[i];d=[int(g[s]=='win')-int(games[0][s]=='win') for s in common]
 mean=sum(d)/500;se=math.sqrt(sum((x-mean)**2 for x in d)/499/500)
 rows.append(dict(mask=i,swaps=i.bit_count(),configuration='; '.join(a+' for '+b for a,b in v[i]['swaps']) or 'Reference',
 wins=sum(g[s]=='win' for s in common),n=500,wr=100*sum(g[s]=='win' for s in common)/500,
 delta_pp=100*mean,lo_pp=100*(mean-1.96*se),hi_pp=100*(mean+1.96*se),
 attempted=len(g),valid=sum(o in valid for o in g.values())))
with (out/'configurations.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(sorted(rows,key=lambda r:-r['wr']))
(out/'seeds.json').write_text(json.dumps(common)+'\n')
(out/'run.json').write_text(json.dumps(dict(base=json.loads((p/'run.json').read_text()),
 extension='Seeds 4500000500–4500000519, all configurations',
 cohort='First 500 seeds jointly valid across all 32 configurations',
 outcomes={str(i):''.join({'win':'W','loss':'L','draw':'D','limit':'R','technical_limit':'T'}[games[i][s]] for s in sorted(games[i])) for i in games},
 hashes={str(x['id']):x['sha256'] for x in v}),indent=2)+'\n')
import html
body=''.join('<tr>'+''.join('<td>'+html.escape(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k in ('configuration','wins','n','wr','delta_pp','lo_pp','hi_pp'))+'</tr>' for r in sorted(rows,key=lambda r:-r['wr']))
(out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Zurgo B4 combinations</title><h1>Zurgo B4 combinations</h1><p>500 jointly valid paired seeds per configuration. Intervals are approximate and unadjusted. Selection of the best of 31 is exploratory.</p><p><a href="configurations.csv">All configurations</a> · <a href="run.json">Run evidence</a> · <a href="seeds.json">Paired seeds</a></p><table border="1"><tr><th>Configuration</th><th>Wins</th><th>N</th><th>WR %</th><th>Δ pp</th><th>95% low</th><th>95% high</th></tr>'+body+'</table>')
print('reference',rows[0])
for r in sorted(rows[1:],key=lambda r:-r['wr'])[:8]:print(r)
