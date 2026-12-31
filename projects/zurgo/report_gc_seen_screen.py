"""Report the capped, unpaired single-swap cohort without rerunning games."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import html
import json
from pathlib import Path
import sys
from .run_gc_seen_screen import ROOT, MAIN, CANDIDATES, VALID
from .report_gc_finalists import wilson
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land
def csv_write(path, rows):
    with path.open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)



def build(folder):
    cfg=json.loads(MAIN.read_text())
    deck=set(cfg['maindeck'])|{'Zurgo Stormrender'}
    data,_=submitted()
    data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
    stats={c:{m:Counter() for m in ('overall','drawn','played','t4','tutored')}
           for c in deck|set(CANDIDATES)}
    source=defaultdict(Counter)
    arms=defaultdict(Counter)
    outcomes=Counter()
    with gzip.open(folder/'games.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line)
            outcomes[r['outcome']]+=1
            if r['outcome'] not in VALID:continue
            name,cut=r['candidate'],r['cut']
            active=(deck-{cut})|{name}
            win=int(r['outcome']=='win')
            arm=arms[name,cut]
            arm.update(n=1,wins=win)
            for m in ('drawn','played','t4'):
                if name in r.get(m,[]):arm.update({m+'_n':1,m+'_wins':win})
            for c in active:stats[c]['overall'].update(n=1,wins=win)
            for m in ('drawn','played','t4','tutored'):
                for c in set(r.get(m,[]))&active:
                    if c=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                    stats[c][m].update(n=1,wins=win)
            for card,tutor in {(x.get('card'),x.get('source')) for x in r.get('tutor_access',[])}:
                if card in active:source[card,tutor].update(n=1,wins=win)
    rows=[]
    for c in sorted(stats):
        typ=data.get(c,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if c=='Zurgo Stormrender' else 'Land' if is_land(c,data)
             else 'Mana/Ramp' if c in ['Sol Ring','Arcane Signet','Dark Ritual','Jeska\'s Will','Talisman of Conviction','Talisman of Hierarchy']
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ
             else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=c,origin='GC candidate' if c in CANDIDATES else 'Main',category=cat)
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
    csv_write(folder/'cards.csv',rows)
    csv_write(folder/'cuts.csv',[dict(candidate=n,cut=c,**{k:v[k] for k in
        ('n','wins','drawn_n','drawn_wins','played_n','played_wins','t4_n','t4_wins')})
        for (n,c),v in sorted(arms.items())])
    with (folder/'sources.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['bracket','card','origin','source','n','wr'],lineterminator='\n');w.writeheader()
        for (c,t),v in sorted(source.items(),key=lambda x:str(x[0])):
            w.writerow(dict(bracket='B4',card=c,origin='GC candidate' if c in CANDIDATES else 'Main',
                            source=t,n=v['n'],wr=100*v['wins']/v['n']))
    (folder/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    complete=json.loads((folder/'complete.json').read_text())
    summary=dict(outcomes=dict(outcomes),technical_limits=outcomes['limit']+outcomes['technical_limit'],
        metric_schema='tutor-draw-separate-board-played-v2',run=complete,
        description='Unpaired B4 single random nonland cuts. Coverage capped at 5,000 attempts. Drawn includes successful fetches; tutor access separate.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(candidates=CANDIDATES,method='random single cut',target=500),indent=2)+'\n')
    (folder/'analysis.md').write_text('# Zurgo GC screen\n\n'
        'The new Bolas / Jeska main is the reference. Each game replaces one randomly '
        'selected eligible nonland card with one candidate. Top 20 Drawn cards and '
        "Teferi's Protection are protected. No paired reference was run. "
        'The shared 5,000-attempt ceiling can stop the screen before 500 Drawn '
        'observations per candidate. All card metrics use valid games with the card '
        'in the starting list. Conditional win rates are descriptive. Cuts are '
        'not controlled pairwise comparisons. See cuts.csv for coverage per cut.\n')
    with (folder/'analysis.md').open('a',encoding='utf8') as f:
        f.write(f"\n## Results\n\n{complete['attempts']} attempts; "
                f"{sum(outcomes[k] for k in VALID)} valid games. "
                f"{complete['seconds']:.1f} seconds. Neither candidate reached 500 Drawn.\n\n"
                "| Card | Drawn wins/N | Played wins/N | T4 wins/N |\n"
                "|---|---:|---:|---:|\n")
        for r in rows:
            if r['card'] in CANDIDATES:
                f.write('| '+r['card']+' | '+' | '.join(
                    str(r[m+'_wins'])+'/'+str(r[m+'_n']) for m in ('drawn','played','t4'))+' |\n')
        f.write("\nEach cut has approximately 50 valid games and only a handful of "
                "incoming Drawn observations. Cut-level rankings are exploratory. "
                "There is no matched baseline or causal estimate of a replacement. "
                "The 5,000-attempt budget is exhausted.\n")
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    page=render_run(folder,'B4','Zurgo B4 — GC Drawn coverage',
                    'Unpaired single random swaps against the Bolas / Jeska main. See analysis and cut-level CSV.')
    page=page.replace('</body>','<p><a href="cuts.csv">Cut-level observations</a> · '
                      '<a href="plan.json">Plan</a> · <a href="analysis.md">Interpretation</a></p></body>')
    (folder/'report.html').write_text(page)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);build(p.parse_args().folder)
