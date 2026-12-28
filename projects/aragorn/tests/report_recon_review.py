"""Summarise a completed Reconnaissance pilot comparison."""
import argparse
from collections import Counter
import gzip
from html import escape
import json
import math
from pathlib import Path
from statistics import mean, stdev

def main():
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args()
    cfg=json.loads((a.run/'run.json').read_text())
    if cfg['status']!='finished':raise ValueError('Incomplete run')
    with gzip.open(a.run/'games.jsonl.gz','rt') as f:rows=list(map(json.loads,f))
    arms={}
    for arm in cfg['arms']:
        rr=[r for r in rows if r['arm']==arm]
        if len(rr)!=cfg['games_per_arm'] or len({r['index'] for r in rr})!=len(rr):
            raise ValueError('Incomplete or duplicate '+arm)
        counts=Counter(r['outcome'] for r in rr)
        if set(counts)-{'win','loss','draw','limit'}:raise ValueError('Unexpected outcome')
        metrics=Counter()
        for r in rr:metrics.update(r.get('metrics',{}))
        valid=sum(counts[k] for k in ('win','loss','draw'))
        arms[arm]=dict(counts=dict(counts),valid=valid,wr=counts['win']/valid,
            games_cast_recon=sum(r.get('cast_recon',False) for r in rr),metrics=dict(metrics))
    contrasts={}
    for x,y in [('A2_new','A2_old'),('D1_new','D1_old'),('A2_new','R0'),('D1_new','R0')]:
        xx={r['index']:r for r in rows if r['arm']==x}
        yy={r['index']:r for r in rows if r['arm']==y}
        v=[int(xx[i]['outcome']=='win')-int(yy[i]['outcome']=='win') for i in xx
           if xx[i]['outcome'] in ('win','loss','draw') and yy[i]['outcome'] in ('win','loss','draw')]
        d=mean(v);se=stdev(v)/math.sqrt(len(v))
        contrasts[x+' minus '+y]=dict(n=len(v),difference=d,low=d-1.96*se,high=d+1.96*se,
                                      discordant=sum(z!=0 for z in v))
    out=dict(arms=arms,contrasts=contrasts,method='Paired complete seeds, approximate unadjusted 95% normal intervals.')
    (a.run/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    table=''.join(f"<tr><td>{k}</td><td>{v['counts'].get('win',0)}/{v['valid']}</td><td>{v['wr']:.2%}</td><td>{v['counts'].get('limit',0)}</td><td>{v['games_cast_recon']}</td><td>{v['metrics'].get('withdrawals',0)}</td><td>{v['metrics'].get('postcombat_untaps',0)}</td><td>{v['metrics'].get('mana_generated_after_untap',0)}</td></tr>" for k,v in arms.items())
    cs=''.join(f"<tr><td>{escape(k)}</td><td>{v['n']}</td><td>{100*v['difference']:+.2f} pp</td><td>{100*v['low']:+.2f} to {100*v['high']:+.2f} pp</td></tr>" for k,v in contrasts.items())
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Aragorn B4 Reconnaissance review</title>
<style>body{font:16px/1.5 system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#183044}table{border-collapse:collapse;width:100%}td,th{border:1px solid #c4d2dd;padding:.5rem;text-align:left}th{background:#e2edf5}.scroll{overflow:auto}</style>
<h1>Aragorn B4 — Reconnaissance review</h1><p>600 paired seeds per arm. A2 replaces Intruder Alarm with Reconnaissance. D1 replaces Arcane Denial with Reconnaissance and keeps Alarm. Old uses the previous postcombat-only policy with corrected casting priority. New adds pre-damage withdrawal and safe mana-creature attack consideration.</p>
<div class="scroll"><table><tr><th>Arm</th><th>Wins / valid</th><th>WR</th><th>Limits</th><th>Games cast</th><th>Withdrawals</th><th>Postcombat untaps</th><th>Mana generated after untap</th></tr>"""+table+"""</table></div><h2>Paired comparisons</h2><table><tr><th>Contrast</th><th>Pairs</th><th>Difference</th><th>95% interval</th></tr>"""+cs+"""</table>
<p>Intervals are approximate and unadjusted. A zero-width interval with no observed discordant wins does not establish equivalence. Mana generated is not necessarily spent. Blocker strength is abstracted by the simulator. The policy does not model all responses to targeted removal. The earlier published A2/D1 runs used a negative casting priority and should not be used to assess Reconnaissance.</p>
<p><a href="summary.json">Summary data</a> · <a href="run.json">Run settings</a></p></html>"""
    (a.run/'report.html').write_text(html)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
