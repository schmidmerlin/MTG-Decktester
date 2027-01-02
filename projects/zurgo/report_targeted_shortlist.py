"""Render the targeted N500 screen without ranking deck WR below N800."""
import argparse
from collections import Counter, defaultdict
from html import escape
import gzip
import json
import sys

from . import run_targeted_shortlist as run
from .report_card_randomswap import metric
from .report_mirkwood_bats_slots import card_rows
from .report_current_main_n500 import write_csv
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool

sys.path.insert(0,str(run.base.ROOT/'tools'))
from render_report_shell import render_run


def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=run.Path)
    folder=p.parse_args().folder
    manifest=json.loads((folder/'manifest.json').read_text())
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        raw=list(map(json.loads,f))
    valid=[g for g in raw if g['outcome'] in run.base.VALID]
    refs={g['index']:g for g in valid if g['incoming'] is None}
    games=[g for g in valid if g['incoming'] is not None]
    assert len(refs)==530 and len(games)==3000
    primary=sorted(refs)[:500]
    baseline=[refs[i] for i in primary]
    rows=[]
    for direction,names in [('IN',manifest['incoming']),('OUT',manifest['outgoing'])]:
        for n in names:
            group=([g for g in games if g['incoming']==n] if direction=='IN' else baseline)
            assert len(group)==500
            m=metric(group,n)
            wins=sum(g['outcome']=='win' and n in g.get('drawn',()) for g in group)
            _,lo,hi=interval(wins,m['drawn_n'])
            rows.append(dict(direction=direction,card=n,valid_games=500,**m,
                             drawn_wins=wins,drawn_lo=lo,drawn_hi=hi))
    write_csv(folder/'card_comparison.csv',rows)
    pairs=[]
    for i in manifest['incoming']:
        for o in manifest['outgoing']:
            group=[g for g in games if g['incoming']==i and g['outgoing']==o]
            assert len(group) in (83,84)
            pairs.append(dict(incoming=i,outgoing=o,valid_games=len(group),**metric(group,i)))
    write_csv(folder/'pair_screen.csv',pairs)
    data,_=submitted()
    data.update(load_pool()[3])
    for name in ('randomswap_candidates.json','new_combat_candidates.json'):
        data.update(json.loads((run.HERE/name).read_text()))
    write_csv(folder/'cards.csv',card_rows(manifest['deck'],baseline,data,'baseline'))
    sources=defaultdict(Counter)
    for g in baseline:
        for c,s in {(v['card'],v['source']) for v in g.get('tutor_access',[])}:
            sources[c,s]['n']+=1
            sources[c,s]['wins']+=g['outcome']=='win'
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Main',source=s,n=v['n'],
        wr=100*v['wins']/v['n']) for (c,s),v in sorted(sources.items())],
        ['bracket','card','origin','source','n','wr'])
    wins=sum(g['outcome']=='win' for g in baseline)
    wr,lo,hi=interval(wins,500)
    write_csv(folder/'composition.csv',[dict(bracket='B4',metric='lands',count=36,n=500,wr=wr)])
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',
        report_title='Zurgo B4 · Targeted shortlist N500',completed=500,wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(g['outcome'] for g in baseline)),
        technical_limits=sum(g['outcome'] not in run.base.VALID for g in raw),
        description='Reference table uses 500 games. Candidate ranking uses WR Drawn.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(incoming=manifest['incoming'],
        outgoing=manifest['outgoing'],method=manifest['method']),indent=2,ensure_ascii=False)+'\n')
    ins=sorted((r for r in rows if r['direction']=='IN'),key=lambda r:-r['drawn_wr'])
    outs=[r for r in rows if r['direction']=='OUT']
    def line(r):
        return (f"| {r['card']} | {r['drawn_wins']}/{r['drawn_n']} | {r['drawn_wr']:.1f}% | "
                f"{r['played_wr']:.1f}% | {r['t4_wr']:.1f}% |")
    md=['# Zurgo B4 targeted shortlist N500','',
        '## IN candidates','',
        '| Card | Drawn wins / N | WR Drawn | WR Played | WR T4 |',
        '|---|---:|---:|---:|---:|',*[line(r) for r in ins],
        '', '## OUT slots in the reference','',
        '| Card | Drawn wins / N | WR Drawn | WR Played | WR T4 |',
        '|---|---:|---:|---:|---:|',*[line(r) for r in outs],
        '', 'Each IN and OUT has 500 valid games. Each pairing has 83–84 games. '
        'OUT metrics use the matched reference games, since the OUT card is absent from its replacement deck. '
        'The six weakest eligible slots were selected by WR Drawn in the preceding N1000 reference. '
        'The conditional card metrics are exploratory. Deck WR is not used to judge swaps below N800.',
        '', 'The main deck is unchanged. No individual pairing is confirmed by this screen.']
    (folder/'analysis.md').write_text('\n'.join(md)+'\n')
    page=render_run(folder,'B4',summary['report_title'])
    table='<section><h2>IN · WR Drawn</h2><table><tr><th>Card</th><th>Drawn wins / N</th><th>WR Drawn</th><th>WR Played</th><th>WR T4</th></tr>'
    for r in ins:
        table+=(f"<tr><td>{escape(r['card'])}</td><td>{r['drawn_wins']}/{r['drawn_n']}</td>"
                f"<td>{r['drawn_wr']:.1f}%</td><td>{r['played_wr']:.1f}%</td><td>{r['t4_wr']:.1f}%</td></tr>")
    table+='</table><p>N500 per card; N83–84 per pairing. OUT metrics refer to the reference. '
    table+='<a href="card_comparison.csv">IN and OUT</a> · <a href="pair_screen.csv">Pair screen</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+table,1))


if __name__=='__main__':
    main()
