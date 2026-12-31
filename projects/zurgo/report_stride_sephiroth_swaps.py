"""Audit and report the paired single-swap matrix without simulating games."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import html
import json
from pathlib import Path
import sys
from .run_stride_sephiroth_swaps import ROOT,REFERENCE,IN,VALID,TARGET,TOTAL_CAP
from .run_gc_all_cuts import pair_row
from .report_gc_finalists import wilson
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land


def write_csv(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)


def read_gz(path):
    with gzip.open(path,'rt',encoding='utf8') as f:return [json.loads(l) for l in f]


def audit(folder):
    plan=json.loads((folder/'plan.json').read_text())
    baseline=read_gz(REFERENCE/'games.jsonl.gz')
    ref={r['index']:r for r in baseline if r['outcome'] in VALID}
    assert len(ref)==500
    raw=read_gz(folder/'games.jsonl.gz')
    arms=[(n,c) for n in plan['incoming'] for c in plan['outgoing']]
    done=Counter();tried=Counter();idx=0;indices=sorted(ref);group=defaultdict(list)
    # Reconstruct the submitted batches for older error records lacking a cut.
    while idx<len(raw):
        jobs=[]
        for n,c in arms:
            count=min(TARGET-done[n,c],24,len(indices)-tried[n,c])
            if count>0:
                jobs.extend((n,c,i) for i in indices[tried[n,c]:tried[n,c]+count])
                tried[n,c]+=count
        assert jobs and idx+len(jobs)<=len(raw)
        for (n,c,i),r in zip(jobs,raw[idx:idx+len(jobs)]):
            assert r['candidate']==n and r['index']==i and r.get('cut',c)==c
            r['cut']=c
            if r['outcome'] in VALID:
                assert r['seed']==ref[i]['seed'] and r['seat']==ref[i]['seat']
                done[n,c]+=1
            group[n,c].append(r)
        idx+=len(jobs)
    assert len(baseline)+len(raw)<=TOTAL_CAP
    return plan,baseline,ref,raw,group


def build(folder):
    plan,baseline,ref,raw,group=audit(folder)
    cfg=json.loads((REFERENCE/'manifest.json').read_text())
    deck=set(cfg['deck'])|{'Zurgo Stormrender'}
    pairs=[]
    for (n,c),rs in group.items():
        matched={r['index']:ref[r['index']] for r in rs}
        row=pair_row('confirm',n,c,rs,matched)
        pairs.append(row)
    pairs.sort(key=lambda r:(r['candidate'],-(r['delta_pp'] or 0),r['cut']))
    write_csv(folder/'swaps.csv',pairs)
    data,_=submitted();data.update(load_pool()[3])
    names=sorted(deck|set(IN))
    stats={c:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for c in names}
    sources=defaultdict(Counter)
    def collect(r,active):
        if r['outcome'] not in VALID:return
        win=int(r['outcome']=='win')
        for c in active:stats[c]['overall'].update(n=1,wins=win)
        for m in ('drawn','played','t4','tutored'):
            for c in set(r.get(m,[]))&active:
                if c=='Zurgo Stormrender' and m in ('drawn','t4'):continue
                stats[c][m].update(n=1,wins=win)
        for c,t in {(x.get('card'),x.get('source')) for x in r.get('tutor_access',[])}:
            if c in active:sources[c,t].update(n=1,wins=win)
    for r in baseline:collect(r,deck)
    for (n,c),rs in group.items():
        for r in rs:collect(r,(deck-{c})|{n})
    rows=[]
    for c in names:
        typ=data.get(c,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if c=='Zurgo Stormrender' else 'Land' if is_land(c,data)
             else 'Mana/Ramp' if c in ['Sol Ring','Arcane Signet','Dark Ritual',"Jeska's Will",
                                       'Talisman of Conviction','Talisman of Hierarchy']
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ
             else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=c,origin='Testboard' if c in IN else 'Main',category=cat)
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
    source_rows=[dict(bracket='B4',card=c,origin='Testboard' if c in IN else 'Main',source=t,
                      n=v['n'],wr=100*v['wins']/v['n']) for (c,t),v in sorted(sources.items(),key=lambda x:str(x[0]))]
    write_csv(folder/'sources.csv',source_rows or [dict(bracket='B4',card='',origin='',source='',n=0,wr='')])
    (folder/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    outcomes=Counter(r['outcome'] for r in raw)
    complete=json.loads((folder/'complete.json').read_text())
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',
        outcomes=dict(outcomes),technical_limits=outcomes['limit']+outcomes['technical_limit'],
        run=complete,description='Paired B4 single swaps. Card metrics pool the baseline and valid variants only when the card is in the starting list. See swaps.csv for paired comparisons.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(incoming=IN,outgoing=plan['outgoing'],target=TARGET),indent=2)+'\n')
    with (folder/'analysis.md').open('w',encoding='utf8') as f:
        f.write('# Zurgo B4 — Stridehangar and Sephiroth\n\n'
            'Reference: Gamble main, 119/500 wins (23.8%). The ten lowest Drawn WR '
            'nonland cards were selected from the N500 reference. Each incoming card '
            'was tested against each cut, using 300 valid matched seeds and seats. '
            'The same reference games are reused across arms.\n\n'
            f'{len(baseline)+len(raw)} total attempts, including {len(baseline)} baseline '
            f'and {len(raw)} swap attempts. Approximate paired 95% intervals are '
            'unadjusted for multiple comparisons. Card WRs are conditional and may have low N.\n\n'
            '| In | Out | Deck Δ pp | 95% interval | Drawn wins/N | Played wins/N |\n'
            '|---|---|---:|---:|---:|---:|\n')
        for r in sorted(pairs,key=lambda r:-r['delta_pp']):
            f.write(f"| {r['candidate']} | {r['cut']} | {r['delta_pp']:+.1f} | "
                    f"{r['low_pp']:+.1f} to {r['high_pp']:+.1f} | "
                    f"{r['in_drawn_wins']}/{r['in_drawn_n']} | "
                    f"{r['in_played_wins']}/{r['in_played_n']} |\n")
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    page=render_run(folder,'B4','Zurgo B4 — Stridehangar and Sephiroth',
        '20 individual swaps, 300 paired games each. Baseline N500. See swaps.csv for paired differences.')
    def e(x):return html.escape(str(x))
    table='<h2>Paired swaps</h2><p>Approximate 95% intervals, unadjusted for multiple comparisons.</p>'
    table+='<table><thead><tr>'+''.join('<th tabindex="0">'+e(h)+'</th>' for h in
         ('In','Out','N','Delta pp','Low','High','Drawn WR','Drawn N','Played WR','Played N','T4 WR','T4 N'))+'</tr></thead><tbody>'
    for r in sorted(pairs,key=lambda r:-r['delta_pp']):
        vals=[r['candidate'],r['cut'],r['paired_n'],*[f"{r[k]:.1f}" for k in ('delta_pp','low_pp','high_pp')],
              *[v for m in ('drawn','played','t4') for v in
                (f"{r['in_'+m+'_wr']:.1f}%" if r['in_'+m+'_wr'] is not None else '—',r['in_'+m+'_n'])]]
        table+='<tr>'+''.join('<td>'+e(v)+'</td>' for v in vals)+'</tr>'
    table+='</tbody></table><p><a href="swaps.csv">All swaps CSV</a> · <a href="plan.json">Plan</a> · <a href="analysis.md">Analysis</a></p>'
    (folder/'report.html').write_text(page.replace('</body>',table+'</body>'),encoding='utf8')
    return pairs


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path)
    pairs=build(p.parse_args().folder)
    for r in sorted(pairs,key=lambda r:-r['delta_pp']):
        print(r['candidate'],r['cut'],round(r['delta_pp'],2),round(r['low_pp'],2),round(r['high_pp'],2),
              'drawn',r['in_drawn_wins'],r['in_drawn_n'])
