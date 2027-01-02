"""Report the requested B4 candidates, ranked by WR Drawn."""
import argparse
from collections import Counter, defaultdict
from html import escape
import gzip
import json
import sys
from .run_new_combat import IN, OUT, base
from .report_card_randomswap import stats, metric
from .report_mirkwood_bats_slots import card_rows
from .report_current_main_n500 import write_csv
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool
sys.path.insert(0,str(base.ROOT/'tools'))
from render_report_shell import render_run


def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=base.Path)
    folder=p.parse_args().folder
    manifest=json.loads((folder/'manifest.json').read_text())
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        raw=list(map(json.loads,f))
    valid=[g for g in raw if g['outcome'] in base.VALID]
    refs={g['index']:g for g in valid if g['incoming'] is None}
    variants=[g for g in valid if g['incoming'] is not None]
    assert len(refs)==330 and len(variants)==1800
    by_pair=defaultdict(list)
    for g in variants: by_pair[g['incoming'],g['outgoing']].append(g)
    assert all(len(by_pair[i,o])==60 for i in IN for o in OUT)
    rows=[]; usage=[]
    for n in IN:
        gs=[g for o in OUT for g in by_pair[n,o]]
        rows.append(dict(direction='IN',card=n,**metric(gs,n),
                         **stats([(refs[g['index']],g) for g in gs])))
        actions=Counter()
        for g in gs: actions.update(g['actions'])
        usage.append(dict(card=n,played_games=sum(n in g['played'] for g in gs),
                          resolved_triggers=sum(g['usage'].get(n,0) for g in gs),
                          **{k:actions[k] for k in ('alliance_activate','bitterbloom_flash',
                              'rollick_free','ward_paid','ward_counter','uncounterable')}))
    rows.sort(key=lambda r:-float(r['drawn_wr'] or 0))
    for n in OUT:
        gs=[g for i in IN for g in by_pair[i,n]]
        rows.append(dict(direction='OUT',card=n,**metric([refs[g['index']] for g in gs],n),
                         **stats([(refs[g['index']],g) for g in gs])))
    write_csv(folder/'card_comparison.csv',rows)
    write_csv(folder/'pilot_usage.csv',usage)
    pair_rows=[dict(incoming=i,outgoing=o,**stats([(refs[g['index']],g) for g in by_pair[i,o]]))
               for i in IN for o in OUT]
    write_csv(folder/'pair_screen.csv',pair_rows)
    data,_=submitted();data.update(load_pool()[3])
    for name in ('randomswap_candidates.json','new_combat_candidates.json'):
        data.update(json.loads((base.ROOT/'projects/zurgo'/name).read_text()))
    baseline=[refs[k] for k in sorted(refs)[:300]]
    write_csv(folder/'cards.csv',card_rows(manifest['deck'],baseline,data,'baseline'))
    all_cards=[]
    for n in IN:
        gs=[g for g in variants if g['incoming']==n]
        # Each game has its own actual deck, so aggregate per outgoing slot.
        for cut in OUT:
            group=by_pair[n,cut]
            deck=list(manifest['deck']);deck[deck.index(cut)]=n
            for r in card_rows(deck,group,data,n):
                all_cards.append(dict(incoming=n,outgoing=cut,**r))
    write_csv(folder/'cards_by_variant.csv',all_cards)
    wins=sum(g['outcome']=='win' for g in baseline);wr,lo,hi=interval(wins,300)
    sources=defaultdict(Counter)
    for g in baseline:
        for c,s in {(v['card'],v['source']) for v in g.get('tutor_access',[])}:
            sources[c,s]['n']+=1
            sources[c,s]['wins']+=g['outcome']=='win'
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Main',source=s,
        n=v['n'],wr=100*v['wins']/v['n']) for (c,s),v in sorted(sources.items())],
        ['bracket','card','origin','source','n','wr'])
    write_csv(folder/'composition.csv',[dict(bracket='B4',metric='lands',count=36,n=300,wr=wr)])
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',
        report_title='Zurgo B4 · Requested cards N300',completed=300,wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(g['outcome'] for g in baseline)),
        technical_limits=sum(g['outcome'] not in base.VALID for g in raw),
        description='Reference card table uses 300 games. Candidate ranking uses WR Drawn.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(incoming=IN,outgoing=OUT,
        design='N300 per IN and OUT; N60 per pair; shared seeds and seats'),indent=2)+'\n')
    ins=[r for r in rows if r['direction']=='IN']
    md=['# Zurgo B4 requested cards','',
        '| Card | Drawn wins / N | WR Drawn | WR Played | WR T4 | Paired deck delta |',
        '|---|---:|---:|---:|---:|---:|']
    for r in ins:
        w=round(r['drawn_wr']*r['drawn_n']/100)
        md.append(f"| {r['card']} | {w}/{r['drawn_n']} | {r['drawn_wr']:.1f}% | {r['played_wr']:.1f}% | {r['t4_wr']:.1f}% | {r['delta_pp']:+.1f} pp |")
    md+=['','WR Drawn is the primary ranking metric. Drawn samples are small and conditional on drawing the card. '
        'Deck deltas compare matched seeds against the reference and average over six outgoing slots. '
        'Each individual pairing has 60 games and is exploratory.',
        '', 'The requested “Bitterblossom Bearer” was interpreted as Bitterbloom Bearer. '
        'Hexing Squelcher and Deadly Rollick were absent from the reference.',
        '', 'The pilot usage table counts observed actions and resolved triggers. Zero triggers for static abilities is expected. '
        'Opponent casts are modelled through the available development and response windows.',
        '', 'The reference deck remains unchanged. One technical-limit attempt was replaced by a spare seed.']
    (folder/'analysis.md').write_text('\n'.join(md)+'\n')
    page=render_run(folder,'B4',summary['report_title'])
    table='<section><h2>Requested candidates · ranked by WR Drawn</h2><table><tr><th>Card</th><th>Drawn N</th><th>WR Drawn</th><th>WR Played</th><th>WR T4</th><th>Deck delta</th></tr>'
    for r in ins:
        table+=f"<tr><td>{escape(r['card'])}</td><td>{r['drawn_n']}</td><td>{r['drawn_wr']:.1f}%</td><td>{r['played_wr']:.1f}%</td><td>{r['t4_wr']:.1f}%</td><td>{r['delta_pp']:+.1f} pp</td></tr>"
    table+='</table><p>Drawn WR is conditional on drawing the card. Individual pairs have N60. '
    table+='<a href="card_comparison.csv">Comparison</a> · <a href="pilot_usage.csv">Pilot usage</a> · <a href="pair_screen.csv">Pair screen</a> · <a href="cards_by_variant.csv">Variant card data</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+table,1))


if __name__=='__main__':main()
