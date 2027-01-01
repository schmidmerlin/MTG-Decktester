"""Render the completed three-swap comparison without running games."""
import csv
import html
import json
import shutil
from .audit import HERE


def main():
    p=HERE/'results/v4-b4-sol-ring-nonland3-n300'
    labels=['baseline','swap-1','swap-2','swap-3']
    cmp=json.loads((p/'comparison.json').read_text())
    data={}
    for label in labels:
        with (p/label/'cards.csv').open() as f:
            data[label]={r['card']:r for r in csv.DictReader(f)}
    cards=sorted(set().union(*(set(x) for x in data.values())))
    fields=[k+'_'+v for k in ('drawn','played','t4') for v in ('n','wr')]
    with (p/'cards-comparison.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['card']+[label+'_'+k for label in labels for k in fields])
        for c in cards:
            w.writerow([c]+[data[label].get(c,{}).get(k,'') for label in labels for k in fields])
    lines=['# Sol Ring versus the three weakest nonlands · B4 N300','',
        'Selection uses V4 B4 N1000 baseline Drawn WR, N≥100. No protected slots. Lands and commander excluded.',
        'Each arm uses 300 matched seeds and seats, with a fresh shared baseline. Only one card changes per variant.','',
        '| Cut | Win / loss / limit | Valid WR | Paired delta | 95% interval |',
        '|---|---|---:|---:|---:|']
    base=json.loads((p/'baseline/summary.json').read_text())
    lines.append(f"| None | 45 / 251 / 4 | {base['win_ratio']:.2f}% | — | — |")
    for i,cut in enumerate(cmp['cuts'],1):
        label='swap-'+str(i)
        s=json.loads((p/label/'summary.json').read_text());o=s['outcomes'];v=cmp['paired'][label]
        lines.append(f"| {cut} | {o.get('win',0)} / {o.get('loss',0)} / {o.get('limit',0)} | {s['win_ratio']:.2f}% | {v['delta_pp']:+.2f} pp | {v['lo_pp']:+.2f} to {v['hi_pp']:+.2f} pp |")
    lines+=['', 'All intervals include zero. The Flame of Anor cut removes a flexible interaction spell.',
        'Sol Ring Drawn WRs were 29.63% (N54), 36.84% (N57), and 23.21% (N56) in the respective arms.',
        'These small conditional samples do not isolate card contribution. The locked V4 list remains unchanged.', '']
    (p/'analysis.md').write_text('\n'.join(lines))
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf Sol Ring B4 N300</title>
<style>body{font:16px system-ui;margin:24px}td,th{padding:8px;border:1px solid #ccc}table{border-collapse:collapse}</style>
<h1>Gandalf B4 · Sol Ring versus three nonlands</h1>
<p><a href="analysis.md">Analysis</a> · <a href="comparison.json">Paired results</a> · <a href="cards-comparison.csv">All card metrics</a> · <a href="run.json">Run manifest</a></p>
<table><tr><th>Cut</th><th>Wins</th><th>Valid WR</th><th>Paired delta</th><th>95% interval</th></tr>'''
    page+=f"<tr><td>Baseline</td><td>45</td><td>{base['win_ratio']:.2f}%</td><td>—</td><td>—</td></tr>"
    for i,cut in enumerate(cmp['cuts'],1):
        label='swap-'+str(i);s=json.loads((p/label/'summary.json').read_text());v=cmp['paired'][label]
        page+=f"<tr><td>{html.escape(cut)}</td><td>{s['outcomes']['win']}</td><td>{s['win_ratio']:.2f}%</td><td>{v['delta_pp']:+.2f} pp</td><td>{v['lo_pp']:+.2f} to {v['hi_pp']:+.2f}</td></tr>"
    page+='</table><p>N300 per arm. Limits excluded. All swaps are independent.</p></html>'
    (p/'comparison.html').write_text(page)
    for f in ('cards.csv','summary.json','sources.csv','selection.json','composition.csv'):
        shutil.copy2(p/'baseline'/f,p/f)
    standard=(p/'baseline'/'report.html').read_text().replace('<p><a href="cards.csv">','<p><a href="comparison.html">Combined comparison</a> · <a href="cards.csv">')
    (p/'report.html').write_text(standard)


if __name__=='__main__':
    main()
