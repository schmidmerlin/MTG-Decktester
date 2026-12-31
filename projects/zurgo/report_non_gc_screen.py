"""Build a full-card report and descriptive single-cut results from recorded games."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import html
import json
from pathlib import Path
import sys
from .run_non_gc_screen import ROOT,MAIN,POOL,EXTRA,VALID
from .report_gc_finalists import wilson
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land


def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)


def build(folder):
    cfg=json.loads((folder/'main.json').read_text())
    names=json.loads((folder/'plan.json').read_text())['candidates']
    deck=set(cfg['maindeck'])|{'Zurgo Stormrender'}
    data,_=submitted()
    data.update(load_pool()[3])
    data.update(json.loads(EXTRA.read_text()))
    stats={c:{m:Counter() for m in ('overall','drawn','played','t4','tutored')}
           for c in deck|set(names)}
    cuts=defaultdict(Counter)
    sources=defaultdict(Counter)
    outcomes=Counter()
    with gzip.open(folder/'games.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line);outcomes[r['outcome']]+=1
            if r['outcome'] not in VALID:continue
            n,c=r['candidate'],r['cut']
            active=(deck-{c})|{n}
            win=int(r['outcome']=='win')
            arm=cuts[n,c];arm.update(n=1,wins=win)
            for key in ('drawn','played','t4'):
                if n in r.get(key,[]):arm.update({key+'_n':1,key+'_wins':win})
            for card in active:stats[card]['overall'].update(n=1,wins=win)
            for key in ('drawn','played','t4','tutored'):
                for card in set(r.get(key,[]))&active:
                    if card=='Zurgo Stormrender' and key in ('drawn','t4'):continue
                    stats[card][key].update(n=1,wins=win)
            for card,tutor in {(x.get('card'),x.get('source')) for x in r.get('tutor_access',[])}:
                if card in active:sources[card,tutor].update(n=1,wins=win)
    rows=[]
    for c in sorted(stats):
        typ=data.get(c,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if c=='Zurgo Stormrender' else 'Land' if is_land(c,data)
             else 'Mana/Ramp' if c in ['Sol Ring','Arcane Signet','Dark Ritual',"Jeska's Will",
                                       'Talisman of Conviction','Talisman of Hierarchy',"Ashnod's Altar"]
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ
             else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=c,origin='Testboard' if c in names else 'Main',category=cat)
        for m,v in stats[c].items():
            lo,hi=wilson(v['wins'],v['n'])
            row.update({m+'_n':v['n'],m+'_wins':v['wins'],
                        m+'_wr':100*v['wins']/v['n'] if v['n'] else None,m+'_lo':lo,m+'_hi':hi})
        rows.append(row)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in rows if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last:rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in rows:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    write_csv(folder/'cards.csv',rows)
    write_csv(folder/'cuts.csv',[dict(candidate=n,cut=c,**{k:v[k] for k in
        ('n','wins','drawn_n','drawn_wins','played_n','played_wins','t4_n','t4_wins')})
        for (n,c),v in sorted(cuts.items())])
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Testboard' if c in names else 'Main',
        source=t,n=v['n'],wr=100*v['wins']/v['n']) for (c,t),v in sorted(sources.items(),key=lambda x:str(x[0]))]
        or [dict(bracket='B4',card='',origin='',source='',n=0,wr='')])
    (folder/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    complete=json.loads((folder/'complete.json').read_text())
    summary=dict(outcomes=dict(outcomes),technical_limits=outcomes['limit']+outcomes['technical_limit'],
                 metric_schema='tutor-draw-separate-board-played-v2',run=complete,
                 description='Unpaired B4 single random swaps against the accepted Gamble main. Conditional card metrics.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(candidates=names,method='random single cut'),indent=2)+'\n')
    incoming=sorted((r for r in rows if r['card'] in names),key=lambda r:(-r['drawn_wr'] if r['drawn_wr'] is not None else 999,r['card']))
    with (folder/'analysis.md').open('w',encoding='utf8') as f:
        f.write('# Zurgo B4 — non-GC screening\n\nGamble replaces Sephiroth in the reference. '
                'Each game uses one incoming candidate and one random eligible nonland cut. '
                'The shared cap is 5,000 attempts. No matched baseline was run. '
                'Drawn, Played and T4 are conditional win rates. Individual cut samples '
                'are small and cannot establish a causal replacement effect.\n\n'
                f"{sum(outcomes[k] for k in VALID)} valid games; {complete['seconds']:.1f} seconds.\n\n"
                '| Candidate | Drawn wins/N | Played wins/N | T4 wins/N |\n|---|---:|---:|---:|\n')
        for r in incoming:
            f.write('| '+r['card']+' | '+' | '.join(str(r[m+'_wins'])+'/'+str(r[m+'_n'])
                for m in ('drawn','played','t4'))+' |\n')
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    page=render_run(folder,'B4','Zurgo B4 — non-GC screen',
                    'Single random swaps against the Gamble main. See analysis for sample limitations.')
    def esc(x):return html.escape(str(x))
    cells=''.join('<tr><td>'+esc(r['card'])+'</td>'+''.join(
        '<td>'+esc(f"{r[m+'_wr']:.1f}% ({r[m+'_n']})" if r[m+'_wr'] is not None else '—')+'</td>'
        for m in ('drawn','played','t4'))+'</tr>' for r in incoming)
    extra=('<h2>Incoming candidates</h2><table><thead><tr><th>Card</th><th>Drawn</th>'
           '<th>Played</th><th>T4</th></tr></thead><tbody>'+cells+'</tbody></table>'
           '<p><a href="cuts.csv">All cut results</a> · <a href="plan.json">Plan</a> · '
           '<a href="analysis.md">Analysis</a></p>')
    (folder/'report.html').write_text(page.replace('</body>',extra+'</body>'),encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);build(p.parse_args().folder)
