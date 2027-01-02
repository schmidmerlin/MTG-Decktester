"""Render the sequential experiment and independent holdout."""
import argparse
from collections import Counter, defaultdict
from html import escape
import gzip
import json
from pathlib import Path
import sys

from . import run_sequential_n500 as run
from .report_mirkwood_bats_slots import card_rows
from .report_current_main_n500 import write_csv
from .build_standard_reports import interval
from .review_adapter import submitted
from .sideboard_preflight import load_pool

sys.path.insert(0,str(run.runner.base.ROOT/'tools'))
from render_report_shell import render_run


def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    folder=p.parse_args().folder
    manifest=json.loads((folder/'manifest.json').read_text())
    steps=json.loads((folder/'steps.json').read_text())
    hold=json.loads((folder/'holdout.json').read_text())
    with gzip.open(folder/'new_games.jsonl.gz','rt') as f:
        raw=list(map(json.loads,f))
    by_phase=defaultdict(dict)
    for g in raw:
        if run.valid(g):
            by_phase[g['phase']][g['seed']]=g
    original=by_phase['holdout_original']
    combined=by_phase['holdout_combined']
    keys=sorted(set(original)&set(combined))
    baseline=[original[k] for k in keys]
    final=[combined[k] for k in keys]
    ro=by_phase['holdout_reserve_original']
    rc=by_phase['holdout_reserve_combined']
    for k in sorted(set(ro)&set(rc)):
        if len(baseline)==500:
            break
        baseline.append(ro[k])
        final.append(rc[k])
    assert len(baseline)==len(final)==500
    rows=[]
    for s in steps:
        a,b=s['incoming_drawn'],s['outgoing_drawn']
        _,lo,hi=interval(a['wins'],a['n'])
        rows.append(dict(step=s['step'],incoming=s['incoming'],outgoing=s['outgoing'],
            in_drawn_n=a['n'],in_wins=a['wins'],in_wr=a['wr'],in_lo=lo,in_hi=hi,
            out_drawn_n=b['n'],out_wins=b['wins'],out_wr=b['wr'],
            decision=s['decision'],reference_sha256=s['reference_sha256'],
            trial_sha256=s['trial_sha256']))
    write_csv(folder/'steps.csv',rows)
    hold_rows=[]
    for s in steps:
        if s['decision']!='provisional':
            continue
        for n,group,cohort in [(s['incoming'],final,'combined'),(s['outgoing'],baseline,'original')]:
            m=run.drawn(group,n)
            _,lo,hi=interval(m['wins'],m['n'])
            hold_rows.append(dict(card=n,cohort=cohort,drawn_n=m['n'],wins=m['wins'],
                                  drawn_wr=m['wr'],lo=lo,hi=hi))
    write_csv(folder/'holdout_cards.csv',hold_rows)
    data,_=submitted()
    data.update(load_pool()[3])
    for name in ('randomswap_candidates.json','new_combat_candidates.json'):
        data.update(json.loads((run.HERE/name).read_text()))
    write_csv(folder/'cards.csv',card_rows(manifest['original_deck'],baseline,data,'baseline'))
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
        report_title='Zurgo B4 · Sequential N500',completed=500,wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(g['outcome'] for g in baseline)),
        technical_limits=sum(not run.valid(g) for g in raw),
        description='Reference card table uses the independent original holdout.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(order=manifest['order'],
        changes=hold['changes'],rule=manifest['rule']),indent=2,ensure_ascii=False)+'\n')
    md=['# Zurgo B4 · Sequential N500','',
        '| Step | IN | OUT | IN WR Drawn | OUT WR Drawn | Decision |',
        '|---:|---|---|---:|---:|---|']
    for r in rows:
        md.append(f"| {r['step']} | {r['incoming']} | {r['outgoing']} | "
                  f"{r['in_wr']:.1f}% ({r['in_wins']}/{r['in_drawn_n']}) | "
                  f"{r['out_wr']:.1f}% ({r['out_wins']}/{r['out_drawn_n']}) | {r['decision']} |")
    md+=['','The first pair extends its compatible N300 with 200 new games. '
         'Subsequent steps use the current provisional list. An unavailable OUT is replaced '
         'by the next available candidate from the prior screen. A provisional carry requires '
         'higher IN than OUT WR Drawn and at least 50 drawn observations each. '
         'This is a heuristic, not proof of a swap effect.',
         '', 'Independent N500 holdout for original and provisional combined lists. '
         'See holdout_cards.csv for conditional Drawn results. Deck WR below N800 '
         'is not used for decisions. The active main deck is unchanged.',
         '', 'New attempts include the resumed reference run and technical limits. '
         'Prior N300 games are counted once.']
    (folder/'analysis.md').write_text('\n'.join(md)+'\n')
    page=render_run(folder,'B4',summary['report_title'])
    table='<section><h2>Sequential steps · WR Drawn</h2><table><tr><th>IN</th><th>OUT</th><th>IN WR</th><th>OUT WR</th><th>Decision</th></tr>'
    for r in rows:
        table+=(f"<tr><td>{escape(r['incoming'])}</td><td>{escape(r['outgoing'])}</td>"
                f"<td>{r['in_wr']:.1f}% ({r['in_drawn_n']})</td>"
                f"<td>{r['out_wr']:.1f}% ({r['out_drawn_n']})</td><td>{r['decision']}</td></tr>")
    table+='</table><p><a href="steps.csv">Steps</a> · <a href="holdout_cards.csv">Holdout</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+table,1))


if __name__=='__main__':
    main()
