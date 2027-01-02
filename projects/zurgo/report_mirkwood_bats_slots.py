"""Publish the Bats slot comparison and complete per-variant card tables."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
from html import escape
import json
from pathlib import Path
import sys

from .run_mirkwood_bats_slots import REFERENCE, CARD, N
from .run_current_main_n500 import ROOT, VALID
from .report_current_main_n500 import write_csv
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land
sys.path.insert(0,str(ROOT/'tools'))
from render_report_shell import render_run


def card_rows(deck, games, data, origin):
    names=list(dict.fromkeys(['Zurgo Stormrender',*deck]))
    metrics=defaultdict(Counter)
    for g in games:
        win=int(g['outcome']=='win')
        for name in names:
            metrics[name]['overall_n']+=1;metrics[name]['overall_wins']+=win
        for metric in ('drawn','played','t4','tutored'):
            for name in set(g.get(metric,[])) & set(names):
                metrics[name][metric+'_n']+=1;metrics[name][metric+'_wins']+=win
    rows=[]
    for name in names:
        typ=data[name]['type_line'].split(' // ')[0]
        cat=('Commander' if name==names[0] else 'Land' if is_land(name,data)
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ
             else 'Creature' if 'Creature' in typ else 'Utility')
        r=dict(bracket='B4',card=name,origin='Main',category=cat,
               drawn_rank='',played_rank='',t4_rank='',rank_sum='')
        for metric in ('overall','drawn','played','t4','tutored'):
            n=metrics[name][metric+'_n'];w=metrics[name][metric+'_wins'];wr,lo,hi=interval(w,n)
            r.update({metric+'_n':n,metric+'_wins':w,metric+'_wr':wr,metric+'_lo':lo,metric+'_hi':hi})
        rows.append(r)
    for metric in ('drawn','played','t4'):
        last=None
        for i,r in enumerate(sorted((r for r in rows if r[metric+'_n']>=20),
                                    key=lambda r:-r[metric+'_wr']),1):
            if r[metric+'_wr']!=last:rank=i;last=r[metric+'_wr']
            r[metric+'_rank']=rank
    for r in rows:
        ranks=[r[m+'_rank'] for m in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();folder=a.run
    m=json.loads((folder/'manifest.json').read_text());comparison=json.loads((folder/'comparison.json').read_text())
    with gzip.open(REFERENCE/'games.jsonl.gz','rt') as f:
        baseline=[g for g in map(json.loads,f) if g['outcome'] in VALID]
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        raw=list(map(json.loads,f))
    data,_=submitted();data.update(load_pool()[3])
    first=baseline[:N];deck=m['deck']
    rows=card_rows(deck,first,data,'baseline')
    write_csv(folder/'cards.csv',rows)
    by_index={g['index']:g for g in baseline}
    variant_rows=[];flat=[]
    for c in comparison:
        cut=c['cut'];games=[g for g in raw if g['cut']==cut and g['outcome'] in VALID]
        assert len(games)==N
        d=deck.copy();d[d.index(cut)]=CARD
        variant_rows.extend(dict(cut=cut,**r) for r in card_rows(d,games,data,cut))
        flat.append(dict(cut=cut,n=N,attempts=c['attempts'],baseline_wins=c['baseline_wins'],
            variant_wins=c['variant_wins'],baseline_wr=c['baseline_wr'],variant_wr=c['variant_wr'],
            difference_pp=c['difference_pp'],ci_low=c['paired_95_pp'][0],ci_high=c['paired_95_pp'][1],
            bats_drawn_n=c['metrics']['bats_drawn']['n'],bats_drawn_wr=c['metrics']['bats_drawn']['wr'],
            bats_played_n=c['metrics']['bats_played']['n'],bats_played_wr=c['metrics']['bats_played']['wr'],
            bats_t4_n=c['metrics']['bats_t4']['n'],bats_t4_wr=c['metrics']['bats_t4']['wr'],
            bats_triggers=c['bats_triggers']))
    write_csv(folder/'variant_cards.csv',variant_rows)
    write_csv(folder/'comparison.csv',flat)
    src=defaultdict(Counter)
    for g in first:
        for card,source in {(x['card'],x['source']) for x in g.get('tutor_access',[])}:
            src[card,source]['n']+=1;src[card,source]['wins']+=g['outcome']=='win'
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Main',source=s,n=v['n'],
              wr=100*v['wins']/v['n']) for (c,s),v in sorted(src.items())],
              ['bracket','card','origin','source','n','wr'])
    wins=sum(g['outcome']=='win' for g in first);wr,lo,hi=interval(wins,N)
    write_csv(folder/'composition.csv',[dict(bracket='B4',metric='lands',
        count=sum(is_land(n,data) for n in deck),n=N,wr=wr)])
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',report_title='Zurgo B4 · Mirkwood Bats slots N300',
       completed=N,wins=wins,overall_wr=wr,overall_lo=lo,overall_hi=hi,
       outcomes=dict(Counter(g['outcome'] for g in first)),technical_limits=0,
       description='Card table shows the first 300 valid baseline games. Ten matched slot tests are shown above.',
       variants=len(comparison),variant_valid_games=N*len(comparison))
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(type='matched single swaps',incoming=CARD,
        cuts=m['cuts'],protected=m['protected']),indent=2,ensure_ascii=False)+'\n')
    lines=['| Cut | Baseline WR | Bats WR | Δ pp | Paired 95% pp | Bats Drawn WR |',
           '|---|---:|---:|---:|---:|---:|']
    for r in sorted(flat,key=lambda r:-r['difference_pp']):
        lines.append(f"| {r['cut']} | {r['baseline_wr']:.1f}% | {r['variant_wr']:.1f}% | "
            f"{r['difference_pp']:+.2f} | {r['ci_low']:+.2f} to {r['ci_high']:+.2f} | "
            f"{r['bats_drawn_wr']:.1f}% ({r['bats_drawn_n']}) |")
    (folder/'analysis.md').write_text("""# Mirkwood Bats · Zurgo B4

Ten one-for-one swaps, 300 valid matched games each. The unchanged main is the
reference. Cuts are the lowest eligible Drawn WR cards from the previous N500,
excluding the top 20, protected cards and Warren (recently tested separately).
Seeds and seats match; subsequent random events can diverge. Limits are excluded.

"""+'\n'.join(lines)+"""

Intervals are paired bootstrap 95% intervals, unadjusted for ten comparisons.
Small differences and low card exposures do not establish a definitive winner.
Bats triggers on both token creation and token sacrifice. Ordinary deaths and
exile do not trigger it. The pilot retains its normal casting policy.

The main table covers the first 300 valid baseline games. variant_cards.csv
contains all cards for each variant, and comparison.csv contains slot metrics.
The original baseline N500 and per-variant raw logs remain in the project results.
""")
    html=render_run(folder,'B4','Zurgo B4 · Mirkwood Bats slots N300')
    head='<section><h2>Matched slot comparisons</h2><p>300 valid pairs per slot. Δ is Bats minus baseline. Intervals are unadjusted.</p><table><thead><tr>'
    head+=''.join('<th>'+x+'</th>' for x in ['Cut','Baseline WR','Bats WR','Δ pp','95% interval','Bats Drawn WR'])
    head+='</tr></thead><tbody>'
    for r in sorted(flat,key=lambda r:-r['difference_pp']):
        head+='<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in [
            r['cut'],f"{r['baseline_wr']:.1f}%",f"{r['variant_wr']:.1f}%",f"{r['difference_pp']:+.2f}",
            f"{r['ci_low']:+.2f} to {r['ci_high']:+.2f}",f"{r['bats_drawn_wr']:.1f}% ({r['bats_drawn_n']})"] )+'</tr>'
    head+='</tbody></table><p><a href="comparison.csv">Comparison CSV</a> · <a href="variant_cards.csv">All variant cards</a> · <a href="comparison.json">Paired statistics</a></p></section><h2>Baseline card table</h2>'
    (folder/'report.html').write_text(html.replace('</h1>','</h1>'+head,1))


if __name__=='__main__':main()
