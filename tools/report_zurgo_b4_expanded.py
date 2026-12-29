"""Audit and report the paired Zurgo B4 individual-swap matrix."""
import argparse
from collections import Counter, defaultdict
import csv
import html
import json
import math
from pathlib import Path

CODES = {'win':'W','loss':'L','draw':'D','limit':'R','technical_limit':'T'}
VALID = set('WLD')


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def csvout(path, rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def p_exact(a,b):
    n=a+b
    return min(1.0, 2*sum(math.comb(n,i) for i in range(min(a,b)+1))/2**n) if n else 1.0


def paired(x,y):
    d=[(a=='W')-(b=='W') for a,b in zip(x,y) if a in VALID and b in VALID]
    n=len(d)
    if not n:raise ValueError('No paired games')
    a,b=d.count(1),d.count(-1)
    delta=sum(d)/n
    se=math.sqrt(max(0,(sum(v*v for v in d)-n*delta*delta)/(n-1))/n) if n>1 else 0
    return n,a,b,100*delta,100*(delta-1.96*se),100*(delta+1.96*se),p_exact(a,b)


def build(grid,screen,dest):
    grid,screen,dest=Path(grid),Path(screen),Path(dest)
    if not (grid/'complete.json').exists():raise ValueError('Grid incomplete')
    run=json.loads((grid/'run.json').read_text())
    variants=json.loads((grid/'variants.json').read_text())
    if len(variants)!=1+len(run['selection']['incoming'])*len(run['selection']['outgoing']):raise ValueError('Incomplete matrix')
    byid={v['id']:v for v in variants}
    inc=list(run['selection']['incoming']);exc=list(run['selection']['outgoing'])
    games={k:['?']*300 for k in byid}
    access={n:{k:Counter() for k in ('drawn','played','t4')} for n in inc}
    baseline_access={n:{k:Counter() for k in ('drawn','played','t4')} for n in exc}
    outcomes=Counter()
    for line in (grid/'games.jsonl').open(encoding='utf8'):
        r=json.loads(line);vid=r['variant'];i=r['seed']-run['seed'];o=r['outcome']
        if not 0<=i<300 or r['seat']!=i%4 or games[vid][i]!='?':raise ValueError('Seed or seat mismatch')
        code=CODES[o];games[vid][i]=code;outcomes[o]+=1
        if code not in VALID:continue
        targets=baseline_access if vid=='baseline' else {byid[vid]['in']:access[byid[vid]['in']]}
        for n,metrics in targets.items():
            for k in metrics:
                if n in r[k]:
                    metrics[k]['n']+=1;metrics[k]['wins']+=code=='W'
    if any('?' in x for x in games.values()):raise ValueError('Missing games')
    ref=games['baseline']
    rows=[]
    for v in variants[1:]:
        g=games[v['id']]
        n,a,b,d,lo,hi,p=paired(g,ref)
        valid=sum(c in VALID for c in g);wins=g.count('W')
        r=dict(id=v['id'],incoming=v['in'],outgoing=v['out'],lands=36,
            wins=wins,valid=valid,limits=300-valid,paired_n=n,candidate_only=a,reference_only=b,
            wr=100*wins/valid,reference_wr=100*sum(c=='W' for c in ref)/sum(c in VALID for c in ref),
            delta_pp=d,lo_pp=lo,hi_pp=hi,p=p,holm_p=1.0)
        # Lands are unchanged in every swap.
        r['lands']=run.get('land_count',36)
        rows.append(r)
    running=0
    for i,r in enumerate(sorted(rows,key=lambda x:x['p'])):
        running=max(running,min(1,(len(rows)-i)*r['p']));r['holm_p']=running
    def aggregate(names,key,metrics):
        result=[]
        for n in names:
            rr=[r for r in rows if r[key]==n]
            rec=dict(card=n,variants=len(rr),
                mean_wr=sum(r['wr'] for r in rr)/len(rr),
                mean_delta_pp=sum(r['delta_pp'] for r in rr)/len(rr))
            for k,c in metrics[n].items():
                count=c['n'];rec[k+'_n']=count;rec[k+'_wins']=c['wins']
                rec[k+'_wr']=100*c['wins']/count if count else ''
            result.append(rec)
        return sorted(result,key=lambda r:(-r['mean_delta_pp'],-r['mean_wr'],r['card']))
    incoming=sorted(aggregate(inc,'incoming',access),key=lambda r:(-r['mean_wr'],r['card']))
    outgoing=aggregate(exc,'outgoing',baseline_access)
    dest.mkdir(parents=True,exist_ok=False)
    csvout(dest/'swaps.csv',sorted(rows,key=lambda r:-r['delta_pp']))
    csvout(dest/'incoming.csv',incoming);csvout(dest/'outgoing.csv',outgoing)
    dump(dest/'outcomes.json',{k:''.join(v) for k,v in games.items()})
    dump(dest/'run.json',run)
    dump(dest/'swap_validation.json',dict(status='passed',variants=len(rows),games_per_variant=300,
        candidates=inc,slots=exc,outcomes=dict(outcomes),reference_valid=sum(c in VALID for c in ref),
        reference_wins=ref.count('W'),seed=run['seed'],
        uncertainty='Paired normal 95% intervals; exact two-sided discordant-pair binomial p, Holm across all swaps.',
        limitations=['Common seeds and seats, trajectories may diverge.',
                     'Card averages share seeds and variants. Selection is exploratory.',
                     'Limits excluded pairwise; no extra games substituted.']))
    def table(data,columns):
        head=''.join('<th><button onclick="sortTable(this,'+str(i)+')">'+html.escape(label)+'</button></th>' for i,(_,label) in enumerate(columns))
        body=''
        for r in data:
            body+='<tr>'+''.join('<td>'+html.escape(f'{r[k]:.2f}' if isinstance(r[k],float) else str(r[k]))+'</td>' for k,_ in columns)+'</tr>'
        return '<table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table>'
    cols=[('card','Card'),('mean_wr','Deck WR %'),('mean_delta_pp','Δ paired pp'),
          ('drawn_wr','Drawn WR %'),('drawn_n','Drawn N'),('played_wr','Played WR %'),
          ('played_n','Played N'),('t4_wr','T4 WR %'),('t4_n','T4 N')]
    sw=[('incoming','In'),('outgoing','Out'),('wr','Deck WR %'),('paired_n','Pairs'),
        ('delta_pp','Δ pp'),('lo_pp','95% low'),('hi_pp','95% high'),('holm_p','Holm p')]
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Zurgo B4 individual swaps</title>
<style>html{-webkit-text-size-adjust:none}body{font:15px system-ui;margin:2rem;color:#20252a}table{border-collapse:collapse;margin-bottom:2rem}td,th{padding:.4rem .7rem;border-bottom:1px solid #ccd2d9;white-space:nowrap}th{background:#e5e7eb}button{cursor:pointer;border:0;font-weight:bold;background:transparent}</style>
<h1>Zurgo B4 individual swaps</h1><p>400 individual swaps, 300 attempted games each, paired with a shared reference. REFERENCE</p>
<p>Δ is the paired deck win-rate change. Incoming card metrics pool all 20 slots. Outgoing card metrics use the unchanged reference; their Δ measures removing the card across the 20 replacements. Shared seeds and selection make rankings exploratory. Limits are excluded pairwise.</p>
<p><a href="swaps.csv">All swaps</a> · <a href="incoming.csv">Incoming</a> · <a href="outgoing.csv">Outgoing</a> · <a href="run.json">Run</a> · <a href="swap_validation.json">Validation</a></p>
<h2>Incoming cards</h2>INCOMING<h2>Outgoing slots</h2>OUTGOING<h2>Individual swaps</h2>SWAPS
<script>function sortTable(b,i){let t=b.closest('table'),rs=[...t.tBodies[0].rows];let d=b.dataset.dir==='1'?-1:1;b.dataset.dir=d;rs.sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return d*(x.trim()!==''&&y.trim()!==''&&Number.isFinite(+x)&&Number.isFinite(+y)?+x-+y:x.localeCompare(y))});rs.forEach(r=>t.tBodies[0].appendChild(r))}</script></html>'''
    refn=sum(c in VALID for c in ref)
    page=page.replace('REFERENCE',f'Reference {ref.count("W")}/{refn} valid games ({100*ref.count("W")/refn:.2f}%).')
    page=page.replace('INCOMING',table(incoming,cols)).replace('OUTGOING',table(outgoing,cols))
    page=page.replace('SWAPS',table(sorted(rows,key=lambda r:-r['delta_pp']),sw))
    page=page.replace('400 individual swaps',f'{len(rows)} individual swaps').replace('all 20 slots',f'all {len(exc)} slots').replace('the 20 replacements',f'the {len(inc)} replacements').replace('across 400',f'across {len(rows)}')
    (dest/'report.html').write_text(page,encoding='utf8')
    from tools.paired_swap_validation import validate_paired_report
    return validate_paired_report(dest)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('grid');p.add_argument('screen');p.add_argument('destination')
    a=p.parse_args();print(build(a.grid,a.screen,a.destination))
