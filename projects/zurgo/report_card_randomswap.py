"""Report the approved card-level randomswap, preserving paired seed clusters."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
from html import escape
import json
import random
import sys
from .run_card_randomswap import IN,OUT,base
from .build_standard_reports import interval
from .report_mirkwood_bats_slots import card_rows
from .report_current_main_n500 import write_csv
from .review_adapter import submitted
from .sideboard_preflight import load_pool

sys.path.insert(0,str(base.ROOT/'tools'))
from render_report_shell import render_run


def stats(pairs):
    # Resample matched seed clusters, including repeated seeds in OUT analyses.
    by_seed=defaultdict(lambda:[0,0])
    for a,b in pairs:
        v=by_seed[b['index']]
        v[0]+=int(b['outcome']=='win')-int(a['outcome']=='win');v[1]+=1
    clusters=list(by_seed.values());n=len(pairs)
    rng=random.Random(778923)
    draws=[]
    for _ in range(2500):
        sample=rng.choices(clusters,k=len(clusters))
        draws.append(100*sum(x for x,y in sample)/sum(y for x,y in sample))
    draws.sort()
    aw=sum(a['outcome']=='win' for a,b in pairs)
    bw=sum(b['outcome']=='win' for a,b in pairs)
    return dict(n=n,unique_seeds=len(clusters),baseline_wr=100*aw/n,variant_wr=100*bw/n,
                delta_pp=100*(bw-aw)/n,ci_low=draws[62],ci_high=draws[2437])


def metric(rows,card):
    out={}
    for m in ('drawn','played','t4','tutored'):
        selected=[g for g in rows if card in g.get(m,())]
        wins=sum(g['outcome']=='win' for g in selected)
        out[m+'_n']=len(selected)
        out[m+'_wr']=100*wins/len(selected) if selected else ''
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('folder',type=base.Path);a=p.parse_args();folder=a.folder
    manifest=json.loads((folder/'manifest.json').read_text());deck=manifest['deck']
    with gzip.open(folder/'games.jsonl.gz','rt') as f:raw=list(map(json.loads,f))
    valid=[g for g in raw if g['outcome'] in base.VALID]
    refs={g['index']:g for g in valid if g['incoming'] is None}
    variants=[g for g in valid if g['incoming'] is not None]
    assert len(refs)==330 and len(variants)==4200
    by_pair=defaultdict(list)
    for g in variants:by_pair[g['incoming'],g['outgoing']].append(g)
    assert all(len(by_pair[i,o])==50 for i in IN for o in OUT)
    rows=[]
    for n in IN:
        gs=[g for o in OUT for g in by_pair[n,o]]
        pairs=[(refs[g['index']],g) for g in gs]
        rows.append(dict(direction='IN',card=n,**stats(pairs),**metric(gs,n),
                         usage=sum(g['usage'].get(n,0) for g in gs)))
    for oi,n in enumerate(OUT):
        gs=[]
        for j,i in enumerate(IN):
            group=sorted(by_pair[i,n],key=lambda g:g['index'])
            random.Random(91000+oi*100+j).shuffle(group)
            gs.extend(group[:22 if (j-oi)%14<6 else 21])
        assert len(gs)==300
        pairs=[(refs[g['index']],g) for g in gs]
        pooled=[g for i in IN for g in by_pair[i,n]]
        ps=stats([(refs[g['index']],g) for g in pooled])
        rows.append(dict(direction='OUT',card=n,**stats(pairs),
                         **metric([refs[g['index']] for g in gs],n),
                         usage='',pooled_n=700,pooled_delta_pp=ps['delta_pp']))
    fields=list(dict.fromkeys(k for r in rows for k in r))
    write_csv(folder/'card_comparison.csv',rows,fields)
    (folder/'card_comparison.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    usage_rows=[]
    for n in IN:
        gs=[g for g in variants if g['incoming']==n]
        actions=Counter()
        for g in gs:actions.update(g.get('actions',{}))
        usage_rows.append(dict(card=n,played_n=metric(gs,n)['played_n'],
            resolved_triggers=sum(g.get('usage',{}).get(n,0) for g in gs),
            winota_hits=actions['winota_hit'],winota_misses=actions['winota_miss'],
            alesha_returns=actions['alesha_return'],kira_attack_entries=actions['kira_enter_attacking'],
            mardu_sacrifices=actions['mardu_ascendancy_sacrifice']))
    write_csv(folder/'pilot_usage.csv',usage_rows)
    pair_rows=[]
    for i in IN:
        for o in OUT:
            gs=by_pair[i,o]
            pair_rows.append(dict(incoming=i,outgoing=o,**stats([(refs[g['index']],g) for g in gs])))
    write_csv(folder/'pair_screen.csv',pair_rows)
    data,_=submitted();data.update(load_pool()[3])
    data.update(json.loads((base.ROOT/'projects/zurgo/randomswap_candidates.json').read_text()))
    baseline=[refs[k] for k in sorted(refs)[:300]]
    write_csv(folder/'cards.csv',card_rows(deck,baseline,data,'baseline'))
    wins=sum(g['outcome']=='win' for g in baseline);wr,lo,hi=interval(wins,300)
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',
        report_title='Zurgo B4 · Card randomswap N300',completed=300,wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(g['outcome'] for g in baseline)),
        technical_limits=sum(g['outcome'] not in base.VALID for g in raw),
        description='Baseline card table: 300 valid games. IN and OUT effects are averaged over the opposite pool.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(incoming=IN,outgoing=OUT,
        design='300 per IN, 300 balanced subset per OUT; 50 per pair, exploratory'),indent=2,ensure_ascii=False)+'\n')
    src=defaultdict(Counter)
    for g in baseline:
        for c,s in {(v['card'],v['source']) for v in g.get('tutor_access',[])}:
            src[c,s]['n']+=1;src[c,s]['wins']+=g['outcome']=='win'
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Main',source=s,n=v['n'],
        wr=100*v['wins']/v['n']) for (c,s),v in sorted(src.items())],
        ['bracket','card','origin','source','n','wr'])
    write_csv(folder/'composition.csv',[dict(bracket='B4',metric='lands',count=36,n=300,wr=wr)])
    def fmt(x):return f'{x:.1f}%' if isinstance(x,(float,int)) else '—'
    def line(r):
        return [r['card'],str(r['n']),f"{r['delta_pp']:+.2f}",f"{r['ci_low']:+.2f} to {r['ci_high']:+.2f}",
                fmt(r['drawn_wr'])+f" ({r['drawn_n']})",fmt(r['played_wr'])+f" ({r['played_n']})",
                fmt(r['t4_wr'])+f" ({r['t4_n']})"]
    heads=['Card','N','Δ deck WR pp','95% interval','Drawn WR (N)','Played WR (N)','T4 WR (N)']
    sections=[];md=['# Zurgo B4 card randomswap','',f'Baseline: {wr:.1f}% ({wins}/300).',
        '', '4,200 swap games, 330 valid reference games including 30 reserves. '
        'Each IN has 300 games, each OUT uses a preassigned balanced 300 of 700 observations. '
        'Positive Δ means the swap improved deck WR. Intervals resample matched seeds and are unadjusted. '
        'OUT effects include the replacement cards; individual pairs have only N50.','']
    for direction in ('IN','OUT'):
        selected=sorted((r for r in rows if r['direction']==direction),key=lambda r:-r['delta_pp'])
        md+=['## '+direction,'','| '+' | '.join(heads)+' |','|'+'|'.join(['---']*len(heads))+'|']
        md+=['| '+' | '.join(line(r))+' |' for r in selected];md+=['']
        html='<h2>'+direction+'</h2><table><thead><tr>'+''.join('<th>'+escape(h)+'</th>' for h in heads)+'</tr></thead><tbody>'
        html+=''.join('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in line(r))+'</tr>' for r in selected)
        sections.append(html+'</tbody></table>')
    md+=['Conditional card WR is observational. Tutor access is separate. '
          'The OUT metrics describe the removed card in matched reference games. '
          'No mainboard changes were made. See card_comparison.csv, pair_screen.csv and pilot_usage.csv.',
          '', 'Pilot usage counts resolved triggered abilities and selected actions. Activated abilities and replacement effects are not comprehensively counted. A zero trigger count does not establish non-use. See the usage CSV for Winota hits, Alesha returns and other recorded actions.']
    (folder/'analysis.md').write_text('\n'.join(md)+'\n')
    page=render_run(folder,'B4',summary['report_title'])
    intro='<section><p>Positive Δ indicates improvement from the swap. OUT rows measure removal plus replacement. '
    intro+='Each card uses N300; individual pairs N50. Intervals are unadjusted.</p>'+''.join(sections)
    intro+='<p><a href="card_comparison.csv">Card comparison</a> · <a href="pair_screen.csv">Pair screen</a> · <a href="pilot_usage.csv">Pilot usage</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+intro,1))


if __name__=='__main__':main()
