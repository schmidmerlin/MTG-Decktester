"""Build a static report from the recorded Witch and individual-swap runs."""
import argparse
import csv
import gzip
import html
import json
import math
from pathlib import Path
from collections import Counter


def read(path):
    return json.loads(path.read_text())


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    a=p.parse_args(); run=a.run
    with gzip.open(run/'reference.jsonl.gz','rt') as f:
        refs=[json.loads(l) for l in f]
    valid={'win','loss','draw'}
    refs=[r for r in refs if r['outcome'] in valid]
    assert len(refs)==300
    results=[read(run/'witch.json'),*read(run/'planned.json')]
    assert len(results)==15 and all(r['n']==300 for r in results)
    allcards=set()
    for r in results:
        for m in r['metrics'].values():
            allcards.update(k.rsplit('|',1)[0] for k in m)
    for row in refs:
        for m in ('drawn','played','t4','tutored'):
            allcards.update(row.get(m,()))
    with (run/'variant-cards.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(['variant','card','metric','n','wins','wr'])
        for m in ('drawn','played','t4','tutored'):
            ns=Counter(n for row in refs for n in set(row.get(m,())))
            wins=Counter(n for row in refs if row['outcome']=='win' for n in set(row.get(m,())))
            for n in sorted(allcards):
                w.writerow(['reference',n,m,ns[n],wins[n],100*wins[n]/ns[n] if ns[n] else ''])
        for r in results:
            for m,vals in r['metrics'].items():
                for n in sorted(allcards):
                    count=vals.get(n+'|n',0); wins=vals.get(n+'|wins',0)
                    w.writerow([r['id'],n,m,count,wins,100*wins/count if count else ''])
    refmap={r['index']:r for r in refs}
    extra=run/'reference-extra.jsonl.gz'
    if extra.exists():
        with gzip.open(extra,'rt') as f:
            refmap.update((r['index'],r) for r in map(json.loads,f) if r['outcome'] in valid)
    swaps=[]
    for r in results:
        with gzip.open(run/(r['id']+'.jsonl.gz'),'rt') as f:
            pairs=[(g,refmap[g['index']]) for g in map(json.loads,f) if g['outcome'] in valid]
        assert len(pairs)==300
        a=sum(g['outcome']=='win' and b['outcome']!='win' for g,b in pairs)
        b=sum(g['outcome']!='win' and h['outcome']=='win' for g,h in pairs)
        assert abs(r['delta_pp']-100*(a-b)/300)<1e-8
        d=a+b
        p=min(1.0,2*sum(math.comb(d,k) for k in range(min(a,b)+1))/2**d)
        swaps.append(dict(id=r['id'],incoming=r['incoming'],outgoing=r['outgoing'],lands=36,
            wins=r['wins'],valid=300,limits=sum(v for k,v in r['outcomes'].items()
                if k in ('limit','technical_limit')),paired_n=300,candidate_only=a,reference_only=b,
            wr=100*r['wins']/300,reference_wr=100*r['reference_wins']/300,
            delta_pp=r['delta_pp'],lo_pp=r['lo_pp'],hi_pp=r['hi_pp'],p=p))
    previous=0
    for i,r in enumerate(sorted(swaps,key=lambda s:s['p'])):
        previous=max(previous,min(1,r['p']*(len(swaps)-i)))
        r['holm_p']=previous
    with (run/'swaps.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(swaps[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(swaps)
    (run/'swap_validation.json').write_text(json.dumps(dict(status='passed',
        variants=len(swaps),games_per_variant=300),indent=2)+'\n')
    rows=[]
    for r in results:
        esc=html.escape
        rows.append('<tr><td>'+esc(r['incoming'])+'</td><td>'+esc(r['outgoing'])+
            f"</td><td>{r['wins']}/300</td><td>{100*r['wins']/300:.2f}%</td>"
            f"<td>{r['reference_wins']}/300</td><td>{r['delta_pp']:+.2f}</td>"
            f"<td>[{r['lo_pp']:+.2f}, {r['hi_pp']:+.2f}]</td></tr>")
    w=results[0]; metrics=w['metrics']
    def cardmetric(m,n):
        c=metrics[m]; count=c.get(n+'|n',0); wins=c.get(n+'|wins',0)
        return f'{wins}/{count} ({100*wins/count:.2f}%)' if count else '–'
    name=w['incoming']
    body='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Zurgo B4 Swap-Tests</title>
<style>body{font:16px system-ui;max-width:1100px;margin:2em auto;padding:0 1em;color:#172333}table{border-collapse:collapse;width:100%}td,th{padding:.55em;text-align:left;border-bottom:1px solid #ddd}th{background:#e9eff7}a{color:#185ca5}</style>
<h1>Zurgo B4 – Witch Enchanter und Einzeltausche</h1>
<p>Je 300 gültige gepaarte Partien, gleiche Seeds und Sitzplätze. Positive Differenzen begünstigen den Tausch. Die Intervalle sind approximative 95%-Intervalle der gepaarten Sieg-Differenz. Mehrfachvergleiche erhöhen die Wahrscheinlichkeit zufälliger Spitzenwerte.</p>
<p><a href="variant-cards.csv">Kartenmetriken aller Varianten</a> · <a href="swaps.csv">Gepaarte Tausche</a> · <a href="summary.json">Zusammenfassung</a> · <a href="manifest.json">Testparameter</a></p>'''
    body+=f'<p>Witch Enchanter: Drawn {cardmetric("drawn",name)}, Played {cardmetric("played",name)}, T4 {cardmetric("t4",name)}. Land-/Cast-/ETB-Ereignisse {html.escape(str(w["witch"]))}.</p>'
    body+='<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ['In','Out','Siege','WR','Referenzsiege','Δ pp','95% pp'])+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'
    (run/'report.html').write_text(body,encoding='utf8')
    compact=[{k:v for k,v in r.items() if k!='metrics'} for r in results]
    (run/'summary.json').write_text(json.dumps(dict(reference_outcomes=dict(Counter(r['outcome'] for r in refs)),variants=compact),indent=2,ensure_ascii=False)+'\n')
    (run/'manifest.json').write_text(json.dumps({k:read(run/('manifest-'+k+'.json')) for k in ('witch','planned')},indent=2)+'\n')
    for r in compact: print(r['incoming'], '>',r['outgoing'],r['wins'],r['reference_wins'],round(r['delta_pp'],2))


if __name__=='__main__':
    main()
