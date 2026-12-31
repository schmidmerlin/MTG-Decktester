"""Build the complete card and paired-cut report from recorded games only."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import html
import json
from pathlib import Path
import sys

from .run_gc_all_cuts import GCS, VALID, csv_write
from .report_gc_finalists import wilson
from .run_gc_finalists import plan
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land

ROOT=Path(__file__).resolve().parents[2]


def build(folder):
    deck, _, _, _=plan()
    names=sorted(set(deck)|set(GCS)|{'Zurgo Stormrender'})
    data,_=submitted()
    data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4','tutored')} for n in names}
    sources=defaultdict(Counter)
    outcomes=Counter()
    with gzip.open(folder/'games.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line)
            outcomes[r['outcome']]+=1
            if r['outcome'] not in VALID:
                continue
            active=set(deck)|{'Zurgo Stormrender'}
            if r['candidate']!='reference':
                active.remove(r['cut'])
                active.add(r['candidate'])
            win=int(r['outcome']=='win')
            for n in active:
                stats[n]['overall'].update(n=1,wins=win)
            for m in ('drawn','played','t4','tutored'):
                for n in set(r.get(m,[])) & active:
                    if n=='Zurgo Stormrender' and m in ('drawn','t4'):
                        continue
                    stats[n][m].update(n=1,wins=win)
            seen=set()
            for access in r.get('tutor_access',[]):
                key=(access.get('card'),access.get('source'))
                if key[0] in active and key not in seen:
                    sources[key].update(n=1,wins=win)
                    seen.add(key)
    cards=[]
    for n in names:
        typ=data.get(n,{}).get('type_line','').split(' // ')[0]
        cat=('Commander' if n=='Zurgo Stormrender' else 'Land' if is_land(n,data)
             else 'Mana/Ramp' if n in ['Sol Ring','Arcane Signet','Dark Ritual','Talisman of Conviction','Talisman of Hierarchy',"Jeska's Will"]
             else 'Interaction/Protection' if any(t in typ for t in ('Instant','Sorcery'))
             else 'Creature' if 'Creature' in typ else 'Utility')
        row=dict(bracket='B4',card=n,origin='GC candidate' if n in GCS else 'Main',category=cat)
        for m,c in stats[n].items():
            lo,hi=wilson(c['wins'],c['n'])
            row.update({m+'_n':c['n'],m+'_wins':c['wins'],m+'_wr':100*c['wins']/c['n'] if c['n'] else None,
                        m+'_lo':lo,m+'_hi':hi})
        cards.append(row)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in cards if r[m+'_n']>=20),key=lambda r:-r[m+'_wr'])
        last=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=last:
                rank,last=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in cards:
        ranks=[r.setdefault(m+'_rank','') for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    cards.sort(key=lambda r:(r['rank_sum']=='',r['rank_sum'] or 9999,r['card']))
    csv_write(folder/'cards.csv',cards)
    with (folder/'sources.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=['bracket','card','origin','source','n','wr'],lineterminator='\n');w.writeheader()
        for (card,source),c in sorted(sources.items(),key=lambda x:str(x[0])):
            w.writerow(dict(bracket='B4',card=card,origin='GC candidate' if card in GCS else 'Main',
                            source=source,n=c['n'],wr=100*c['wins']/c['n']))
    (folder/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    assert sum(outcomes.values())==4940
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    render_run(folder,'B4',title='Zurgo B4 — individual GC replacements',
               description='184 single-card swaps, paired screen and fresh confirmation. See confirmation.csv and pairs.csv for individual results. Only 24 attempts per screen; selection is uncertain.')
    page=render_run(folder,'B4',title='Zurgo B4 — individual GC replacements',
                    description='184 individual swaps, paired screening and fresh confirmation. See the paired results and limitations.')
    def table(rows, keys):
        e=lambda x:html.escape(str(x if x is not None else ''))
        return ('<table><thead><tr>'+''.join('<th tabindex="0">'+e(k)+'</th>' for k in keys)+
                '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(r.get(k))+'</td>' for k in keys)+
                '</tr>' for r in rows)+'</tbody></table>')
    with (folder/'pairs.csv').open(newline='',encoding='utf8') as f:
        pairs=list(csv.DictReader(f))
    with (folder/'confirmation.csv').open(newline='',encoding='utf8') as f:
        confirmations=list(csv.DictReader(f))
    def display(rows):
        result=[]
        for r in rows:
            d=dict(r)
            for k in ('delta_pp','low_pp','high_pp','in_drawn_wr','in_played_wr','in_t4_wr'):
                d[k]=f"{float(r[k]):.1f}" if r.get(k) else ''
            result.append(d)
        return result
    extra=('<h2>Fresh confirmations</h2><p>Delta is paired deck win rate minus the unchanged reference, '
           'in percentage points. Intervals are approximate 95% paired intervals.</p>'+
           table(display(confirmations),['candidate','cut','paired_n','delta_pp','low_pp','high_pp',
                 'in_drawn_n','in_drawn_wr','in_played_n','in_played_wr','in_t4_n','in_t4_wr']))
    extra+='<h2>All individual screens</h2><p>Only 24 attempts per pair. Rankings are exploratory.</p>'
    extra+=table(display([r for r in pairs if r['phase']=='screen']),
                 ['candidate','cut','paired_n','delta_pp','low_pp','high_pp','in_drawn_n','in_drawn_wr',
                  'in_played_n','in_played_wr','in_t4_n','in_t4_wr','out_drawn_n','out_drawn_wr'])
    extra+=('<p><a href="pairs.csv">All pairs CSV</a> · <a href="confirmation.csv">Confirmations CSV</a> · '
            '<a href="plan.json">Test plan</a> · <a href="analysis.md">Interpretation</a></p>')
    page=page.replace('</body>',extra+'</body>')
    (folder/'report.html').write_text(page,encoding='utf8')
    print('Report built:',len(cards),'cards',dict(outcomes))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path)
    build(p.parse_args().folder)
