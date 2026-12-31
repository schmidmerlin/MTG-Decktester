"""Render the completed tutor screen, counting only cards present in each deck."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from .run_tutor_review import plan, VALID
from .tutor_review_rules import TUTORS
from .build_standard_reports import interval
from .run_b3_presence import is_land

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from render_report_shell import render_run


def write_csv(path, rows, fields=None):
    if fields is None: fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args()
    deck,protected,eligible,cuts,data=plan()
    manifest=json.loads((a.run/'manifest.json').read_text())
    protected=manifest['protected_top20'];eligible=manifest['eligible_out']
    with gzip.open(a.run/'games.jsonl.gz','rt') as f: raw=[json.loads(s) for s in f]
    games=[r for r in raw if r['outcome'] in VALID]
    assert all(sum(r['tutor']==t for r in games)==300 for t in TUTORS)
    metrics=defaultdict(Counter); by_tutor=[]; sources=defaultdict(Counter); composition=defaultdict(Counter); pairs=defaultdict(Counter)
    for g in games:
        names=(set(deck)-{g['cut']})|{g['tutor'],'Zurgo Stormrender'}
        win=int(g['outcome']=='win')
        pair=pairs[g['tutor'],g['cut']]
        pair['n']+=1; pair['wins']+=win
        for metric in ('drawn','played','t4'):
            if g['tutor'] in g.get(metric,[]):
                pair[metric+'_n']+=1; pair[metric+'_wins']+=win
        for n in names:
            metrics[n]['overall_n']+=1;metrics[n]['overall_wins']+=win
        for m in ('drawn','played','t4','tutored'):
            for n in set(g.get(m,[])) & names:
                metrics[n][m+'_n']+=1;metrics[n][m+'_wins']+=win
        for n in set(g.get('tutored',[])):
            sources[n][g['tutor']+'|n']+=1
            sources[n][g['tutor']+'|wins']+=win
        for cat,num in [('lands',36),('creatures',sum('Creature' in data[n]['type_line'].split(' // ')[0] for n in names)),
                        ('ramp',sum(n in {'Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy',
                        "Ashnod\'s Altar",'Phyrexian Altar','Warren Soultrader'} for n in names))]:
            composition[cat,num]['n']+=1;composition[cat,num]['wins']+=win
    rows=[]
    for n in dict.fromkeys(['Zurgo Stormrender']+deck+list(TUTORS)):
        typ=data[n]['type_line'].split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if is_land(n,data) else 'Mana/Ramp' if n in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy')
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=n,origin='Main' if n in deck or n=='Zurgo Stormrender' else 'Testboard',category=cat,
                 drawn_rank='',played_rank='',t4_rank='',rank_sum='')
        for m in ('overall','drawn','played','t4','tutored'):
            c=metrics[n];num=c[m+'_n'];wins=c[m+'_wins'];wr,lo,hi=interval(wins,num)
            row.update({m+'_n':num,m+'_wins':wins,m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        rows.append(row)
    for m in ('drawn','played','t4'):
        ordered=sorted((r for r in rows if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        prev=None
        for i,r in enumerate(ordered,1):
            if r[m+'_wr']!=prev: rank=i;prev=r[m+'_wr']
            r[m+'_rank']=rank
    for r in rows:
        ranks=[r.get(m+'_rank') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    write_csv(a.run/'cards.csv',rows)
    write_csv(a.run/'sources.csv',[dict(bracket='B4',card=n,origin='Main' if n in deck else 'Testboard',source=t,
      n=c[t+'|n'],wr=100*c[t+'|wins']/c[t+'|n']) for n,c in sources.items() for t in TUTORS if c[t+'|n']],
      ['bracket','card','origin','source','n','wr'])
    write_csv(a.run/'composition.csv',[dict(bracket='B4',metric=k,count=n,n=c['n'],wr=100*c['wins']/c['n'])
      for (k,n),c in sorted(composition.items())])
    for t in TUTORS:
        subset=[r for r in games if r['tutor']==t]
        w=sum(r['outcome']=='win' for r in subset)
        r=next(r for r in rows if r['card']==t)
        by_tutor.append(dict(tutor=t,n=len(subset),wins=w,deck_wr=100*w/len(subset),
          **{m+'_'+k:r[m+'_'+k] for m in ('drawn','played','t4','tutored') for k in ('n','wins','wr','lo','hi')}))
    write_csv(a.run/'tutors.csv',by_tutor)
    pair_rows=[]
    for (t,cut),c in sorted(pairs.items()):
        row=dict(tutor=t,cut=cut,n=c['n'],wins=c['wins'],deck_wr=100*c['wins']/c['n'])
        for metric in ('drawn','played','t4'):
            n=c[metric+'_n'];w=c[metric+'_wins'];wr,lo,hi=interval(w,n)
            row.update({metric+'_n':n,metric+'_wins':w,metric+'_wr':wr,metric+'_lo':lo,metric+'_hi':hi})
        pair_rows.append(row)
    write_csv(a.run/'pairs.csv',pair_rows)
    (a.run/'summary.json').write_text(json.dumps(dict(report_title='Zurgo B4 · Tutor review',
      description='1500 valid single-swap games. Each tutor has 300 games; all cuts exclude lands and baseline top 20. '
      'Card metrics use games containing that card. Top tutor access is separate. Seeds and cuts shared across arms.',
      completed=len(games),wins=sum(g['outcome']=='win' for g in games),
      technical_limits=len(raw)-len(games),outcomes=dict(Counter(g['outcome'] for g in raw))),indent=2)+'\n')
    (a.run/'selection.json').write_text(json.dumps(dict(tutors=list(TUTORS),protected_top20=protected,
      eligible_out=eligible),indent=2)+'\n')
    (a.run/'report.html').write_text(render_run(a.run,'B4','Zurgo B4 · Tutor review'))
    print(json.dumps(by_tutor,ensure_ascii=False,indent=2))


if __name__=='__main__': main()
