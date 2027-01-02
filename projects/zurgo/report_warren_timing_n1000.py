"""Render the paired Warren timing comparison from stored game logs."""
import argparse
from collections import Counter
import csv
import gzip
import html
import json
from pathlib import Path
from .extend_warren_timing_n1000 import BASELINE, N
from .warren_analysis import interval, stats, WARREN
from . import run_current_main_n500 as base


def read(path):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        return list(map(json.loads, f))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    folder = p.parse_args().run
    baseline = read(folder/'baseline_games.jsonl.gz')
    policy = read(folder/'paired_policy.jsonl.gz')
    assert len(baseline) == len(policy) == N
    assert all(a['index']==b['index'] for a,b in zip(baseline,policy))
    pairs = [(a,b) for a,b in zip(baseline,policy) if b['outcome'] in base.VALID]
    assert pairs
    arms = {'Baseline':[a for a,b in pairs], 'Timing policy':[b for a,b in pairs]}
    manifest = json.loads((folder/'manifest.json').read_text())
    cfg = json.loads(base.BASE.read_text())
    names = list(dict.fromkeys(cfg['commander'] + cfg['maindeck']))
    rows = []
    for arm, games in arms.items():
        local = []
        for name in names:
            row = dict(arm=arm, card=name)
            for metric in ('overall','drawn','played','t4','tutored'):
                subset = games if metric=='overall' else [g for g in games if name in g.get(metric, [])]
                s = stats(subset)
                ci = s['wilson_95'] or ['', '']
                row.update({metric+'_n':s['games'], metric+'_wins':s['wins'],
                            metric+'_wr':100*s['wins']/s['games'] if s['games'] else '',
                            metric+'_lo':ci[0], metric+'_hi':ci[1]})
            local.append(row)
        for metric in ('drawn','played','t4'):
            ranked = sorted((r for r in local if r[metric+'_n']>=20), key=lambda r:-r[metric+'_wins']/r[metric+'_n'])
            last = None
            for i,r in enumerate(ranked,1):
                rate = r[metric+'_wins']/r[metric+'_n']
                if rate != last:
                    rank, last = i, rate
                r[metric+'_rank'] = rank
        for r in local:
            ranks = [r.get(k+'_rank') for k in ('drawn','played','t4')]
            r['rank_sum'] = sum(ranks) if all(isinstance(v,int) for v in ranks) else ''
        rows.extend(local)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (folder/'comparison_cards.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        writer.writerows(rows)
    reference = Path(BASELINE.parent)/'cards.csv'
    with reference.open(encoding='utf8', newline='') as f:
        categories = {r['card']: r['category'] for r in csv.DictReader(f)}
    policy_rows = []
    for r in rows:
        if r['arm'] == 'Timing policy':
            policy_rows.append(dict(bracket='B4', origin='Main', category=categories[r['card']],
                                    **{k:v for k,v in r.items() if k != 'arm'}))
    with (folder/'cards.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, list(dict.fromkeys(k for r in policy_rows for k in r)))
        writer.writeheader()
        writer.writerows(policy_rows)
    for filename in ('composition.csv', 'selection.json'):
        if filename == 'composition.csv':
            with (folder/filename).open('w', newline='', encoding='utf8') as f:
                writer = csv.DictWriter(f, ['bracket','metric','count','n','wr'])
                writer.writeheader()
                writer.writerow(dict(bracket='B4',metric='lands',count=cfg['lands'],
                                     n=len(pairs),wr=100*sum(b['outcome']=='win' for a,b in pairs)/len(pairs)))
        else:
            (folder/filename).write_text(json.dumps(dict(type='pilot policy comparison',
                deck_sha256=cfg['deck_sha256'],swaps=0),indent=2)+'\n')
    sources = Counter((x['card'],x['source']) for g in arms['Timing policy']
                      for x in g.get('tutor_access', []))
    with (folder/'sources.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.writer(f)
        writer.writerow(['bracket','card','source','accesses'])
        writer.writerows(('B4',card,source,n) for (card,source),n in sorted(sources.items()))
    summary = json.loads((folder/'summary.json').read_text())
    summary.update(outcomes=dict(Counter(g['outcome'] for g in policy)),
                   technical_limits=sum(g['outcome']=='technical_limit' for g in policy))
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    warren = [r for r in rows if r['card']==WARREN]
    comparison = []
    for arm in arms:
        row = next(r for r in warren if r['arm']==arm)
        comparison.append([arm] + [f"{row[k+'_wins']}/{row[k+'_n']} ({row[k+'_wr']:.2f}%)"
                                    if row[k+'_n'] else '—' for k in ('overall','drawn','played','t4')])
    lines = ['# Warren timing policy · B4 N1000', '',
        f"Baseline {summary['baseline']['wins']}/{len(pairs)} ({summary['baseline']['wr']}%).",
        f"Policy {summary['policy']['wins']}/{len(pairs)} ({summary['policy']['wr']}%).",
        f"Difference {summary['difference_pp']} percentage points, paired bootstrap 95% {summary['paired_bootstrap_95_pp']}.",
        '', 'The experimental pilot permits Warren as the only legal main play or when three small',
        'nonattacking creature tokens can be sacrificed for three actual Treasures. Life must be',
        'at least seven and life loss must be allowed. These tokens and three life are spent.',
        'The refund is available as mana, with no guarantee of a useful subsequent spell.',
        '', '| Arm | Overall | Warren Drawn | Warren Played | Warren T4 |',
        '|---|---:|---:|---:|---:|']
    lines += ['| '+' | '.join(row)+' |' for row in comparison]
    lines += ['', 'Policy decision counts: '+json.dumps(summary['policy_events'])+'.',
              'Decision windows can repeat within a game.',
              'Same seeds and seats, with possible action-dependent random divergence.',
              'The first 300 pairs were retained. The extension added 700 policy games and reused',
              'their matching baseline games. No deck or default pilot policy was changed.',
              'Conditional card win rates are observational. The paired comparison has few changed outcomes.']
    md = '\n'.join(lines)+'\n'
    (folder/'analysis.md').write_text(md)
    def table(data):
        return '<table>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in data)+'</table>'
    cardtable = [['Arm','Card','Drawn N','Drawn WR','Played N','Played WR','T4 N','T4 WR','Rank sum']]
    cardtable += [[r['arm'],r['card'],r['drawn_n'],round(r['drawn_wr'],2) if r['drawn_n'] else '',
                   r['played_n'],round(r['played_wr'],2) if r['played_n'] else '',
                   r['t4_n'],round(r['t4_wr'],2) if r['t4_n'] else '',r['rank_sum']] for r in rows]
    (folder/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Warren timing</title>'
        '<style>body{font:16px system-ui;margin:2rem;color:#17202a}table{border-collapse:collapse}'
        'td{border:1px solid #bbb;padding:5px 9px}tr:first-child{background:#263849;color:white}'
        'pre{white-space:pre-wrap}</style><h1>Warren timing · B4 N1000</h1>'
        '<p><a href="cards.csv">Policy card metrics</a> · <a href="comparison_cards.csv">Both arms</a> · <a href="summary.json">Paired summary</a> · '
        '<a href="analysis.md">Analysis</a> · <a href="manifest.json">Run configuration</a></p>'
        '<pre>'+html.escape(md.split('| Arm |')[0])+'</pre>'+
        table([['Arm','Overall','Warren Drawn','Warren Played','Warren T4'],*comparison])+
        '<pre>'+html.escape(md.split('Policy decision counts:')[1])+'</pre><h2>All cards</h2>'+
        table(cardtable))


if __name__ == '__main__':
    main()
