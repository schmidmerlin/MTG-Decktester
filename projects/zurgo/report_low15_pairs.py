"""Publish the N1000 reference, N30 screen and independent N300 finalists."""
import argparse
from collections import Counter, defaultdict
from html import escape
import gzip
import json
import sys

from . import run_low15_pairs as run
from .report_mirkwood_bats_slots import card_rows
from .report_current_main_n500 import write_csv
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool

sys.path.insert(0,str(run.runner.base.ROOT/'tools'))
from render_report_shell import render_run


def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=run.Path)
    folder=p.parse_args().folder
    plan=json.loads((folder/'manifest.json').read_text())
    low=json.loads((folder/'low15.json').read_text())
    screen=json.loads((folder/'screen.json').read_text())
    finalists=json.loads((folder/'final_results.json').read_text())
    with gzip.open(folder/'games.jsonl.gz','rt') as f:
        raw=list(map(json.loads,f))
    valid=[g for g in raw if run.valid(g)]
    baseline=[g for g in valid if g['phase']=='baseline']
    assert len(baseline)==1000
    assert sum(g['phase']=='screen' for g in valid)==2250
    assert sum(g['phase']=='final' for g in valid)==1500
    data,_=submitted()
    data.update(load_pool()[3])
    for name in ('randomswap_candidates.json','new_combat_candidates.json'):
        data.update(json.loads((run.HERE/name).read_text()))
    write_csv(folder/'cards.csv',card_rows(plan['deck'],baseline,data,'baseline'))
    write_csv(folder/'low15.csv',low)
    write_csv(folder/'screen.csv',screen)
    final_rows=[]
    for r in finalists:
        out=next(x for x in low if x['card']==r['outgoing'])
        _,lo,hi=interval(r['wins'],r['n'])
        final_rows.append(dict(incoming=r['incoming'],outgoing=r['outgoing'],
            games=r['valid_games'],drawn_n=r['n'],drawn_wins=r['wins'],drawn_wr=r['wr'],
            drawn_lo=lo,drawn_hi=hi,out_reference_n=out['n'],out_reference_wr=out['wr']))
    final_rows.sort(key=lambda r:-r['drawn_wr'])
    write_csv(folder/'final_pairs.csv',final_rows)
    src=defaultdict(Counter)
    for g in baseline:
        for c,s in {(v['card'],v['source']) for v in g.get('tutor_access',[])}:
            src[c,s]['n']+=1
            src[c,s]['wins']+=g['outcome']=='win'
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=c,origin='Main',source=s,n=v['n'],
        wr=100*v['wins']/v['n']) for (c,s),v in sorted(src.items())],
        ['bracket','card','origin','source','n','wr'])
    wins=sum(g['outcome']=='win' for g in baseline)
    wr,lo,hi=interval(wins,1000)
    write_csv(folder/'composition.csv',[dict(bracket='B4',metric='lands',count=36,n=1000,wr=wr)])
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',
        report_title='Zurgo B4 · Low 15 pairs',completed=1000,wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(g['outcome'] for g in baseline)),
        technical_limits=sum(g['outcome'] not in run.runner.base.VALID for g in raw),
        description='Unchanged N1000 reference, 75 N30 screens and five independent N300 finalists.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(incoming=plan['incoming'],
        outgoing=[r['card'] for r in low],method=plan['method']),indent=2,ensure_ascii=False)+'\n')
    md=['# Zurgo B4 · Low 15 pairs','',
        '| IN | OUT | N drawn | Wins | WR Drawn |',
        '|---|---|---:|---:|---:|']
    for r in final_rows:
        md.append(f"| {r['incoming']} | {r['outgoing']} | {r['drawn_n']} | {r['drawn_wins']} | {r['drawn_wr']:.1f}% |")
    md+=['','Reference N1000; all 75 pairs screened at N30. One pair per IN was selected '
         'using the screen Drawn WR shrunk toward the pooled IN screen WR (20 pseudo-observations), '
         'minus the OUT reference Drawn WR. Each finalist then played N300 on separate seeds.',
         '', 'Selection is exploratory. N30 gives very few draws per pair. The five final '
         'Drawn WRs are conditional and do not establish a causal improvement. Deck WR '
         'is not used to evaluate N300 swaps. No main deck change was made.',
         '', 'Low 15 excludes lands and commander. The OUT reference values are from N1000. '
         'See low15.csv, screen.csv and final_pairs.csv for the complete selection.']
    (folder/'analysis.md').write_text('\n'.join(md)+'\n')
    page=render_run(folder,'B4',summary['report_title'])
    table='<section><h2>N300 finalists · WR Drawn</h2><table><tr><th>IN</th><th>OUT</th><th>Drawn wins / N</th><th>WR Drawn</th></tr>'
    for r in final_rows:
        table+=(f"<tr><td>{escape(r['incoming'])}</td><td>{escape(r['outgoing'])}</td>"
                f"<td>{r['drawn_wins']}/{r['drawn_n']}</td><td>{r['drawn_wr']:.1f}%</td></tr>")
    table+='</table><p>N30 screen per pair, N300 fresh games per finalist. '
    table+='<a href="low15.csv">Low 15</a> · <a href="screen.csv">Screen</a> · <a href="final_pairs.csv">Final pairs</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+table,1))


if __name__=='__main__':
    main()
