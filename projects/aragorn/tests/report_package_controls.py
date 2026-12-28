"""Summarise completed paired package-control games without rerunning them."""
import argparse
from collections import Counter, defaultdict
import gzip
from html import escape
import json
import math
from pathlib import Path
from statistics import mean, stdev

DESCRIPTIONS = {
 'R0':'Original deck, Alarm and mana package retained; both Thalia taxes active',
 'R1':'Generic creatures replace the 10 inherent mana dorks; shared enablers and Alarm remain',
 'A1':'Remove Intruder Alarm; 98-card library',
 'A2':'Intruder Alarm → Reconnaissance',
 'B1':'Keep seven cheap dorks; generic controls replace three scaling dorks and Inga/Enduring',
 'B2':'Keep cheap and scaling dorks; generic controls replace Inga and Enduring',
 'B3':'Generic controls replace all ten dorks and Inga/Enduring; remove Alarm',
 'C1':'R1 without Alarm; 98-card library',
 'D1':'Arcane Denial → Reconnaissance; Alarm retained',
 'E0':'Thalia body retained; neither tax active',
 'Eself':'Thalia body retained; only own tax active',
 'Eenemy':'Thalia body retained; only opponent tax active',
}
def contrast(rows, weights):
    ids = set.intersection(*(set(rows[k]) for k in weights))
    vals = [sum(w*int(rows[k][i]['outcome']=='win') for k,w in weights.items())
            for i in sorted(ids)
            if all(rows[k][i]['outcome'] in ('win','loss','draw') for k in weights)]
    if len(vals)<2: return dict(n=len(vals),difference=None,low=None,high=None)
    d=mean(vals); se=stdev(vals)/math.sqrt(len(vals))
    return dict(n=len(vals),difference=d,low=d-1.96*se,high=d+1.96*se)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('run',type=Path)
    a=p.parse_args()
    cfg=json.loads((a.run/'run.json').read_text())
    if cfg['status']!='finished': raise ValueError('Incomplete run')
    rows=defaultdict(dict)
    with gzip.open(a.run/'games.jsonl.gz','rt') as f:
        for r in map(json.loads,f):
            k,i=r['test'],r['index']
            if i in rows[k]: raise ValueError('Duplicate seed index')
            rows[k][i]=r
    for k in DESCRIPTIONS:
        if len(rows[k])!=cfg['games_per_test']: raise ValueError('Incomplete '+k)
    result={}
    for k,desc in DESCRIPTIONS.items():
        counts=Counter(r['outcome'] for r in rows[k].values())
        if set(counts)-{'win','loss','draw','limit'}: raise ValueError('Unexpected outcome')
        n=sum(counts[x] for x in ('win','loss','draw'))
        result[k]=dict(description=desc,counts=dict(counts),valid=n,win_rate=counts['win']/n,
                       vs_R0=contrast(rows,{k:1,'R0':-1}) if k!='R0' else None)
    pairs={
      'Alarm with original dorks':{'R0':1,'A1':-1},
      'Alarm with generic dorks':{'R1':1,'C1':-1},
      'Alarm × inherent dorks':{'R0':1,'A1':-1,'R1':-1,'C1':1},
      'Shared enablers with scaling':{'R0':1,'B2':-1},
      'Shared enablers with generic dorks, no Alarm':{'C1':1,'B3':-1},
      'Inherent dorks without Alarm':{'A1':1,'C1':-1},
      'Scaling with shared enablers, relative to cheap-only':{'B2':1,'B1':-1},
      'Recon versus removal':{'A2':1,'A1':-1},
      'Thalia own tax, enemy off':{'Eself':1,'E0':-1},
      'Thalia enemy tax, own off':{'Eenemy':1,'E0':-1},
      'Thalia both vs neither':{'R0':1,'E0':-1},
      'Thalia interaction':{'R0':1,'Eself':-1,'Eenemy':-1,'E0':1},
    }
    contrasts={k:contrast(rows,w) for k,w in pairs.items()}
    out=dict(tests=result,contrasts=contrasts,
       method='Paired seed-index contrasts, complete valid games only; normal 95% intervals, unadjusted for multiple comparisons.')
    (a.run/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    def fmt(x):
        if not x or x['difference'] is None:return '—'
        return f"{100*x['difference']:+.2f} pp ({100*x['low']:+.2f} to {100*x['high']:+.2f}), n={x['n']}"
    table=''.join(f"<tr><td>{k}</td><td>{escape(v['description'])}</td><td>{v['counts'].get('win',0)}/{v['valid']}</td><td>{100*v['win_rate']:.2f}%</td><td>{v['counts'].get('limit',0)}</td><td>{fmt(v['vs_R0'])}</td></tr>" for k,v in result.items())
    comp=''.join(f'<tr><td>{escape(k)}</td><td>{fmt(v)}</td></tr>' for k,v in contrasts.items())
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Aragorn B4 package controls</title>
<style>body{font:16px/1.5 system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#183044}table{border-collapse:collapse;width:100%}td,th{border:1px solid #c4d2dd;padding:.5rem;text-align:left}th{background:#e2edf5}tr:nth-child(even){background:#f1f5f8}.scroll{overflow:auto}</style>
<h1>Aragorn B4 package controls</h1><p>600 scheduled games per configuration. Win rates use completed games. Draws and technical limits are reported separately in the data. Synthetic vanilla creatures are diagnostic controls, not legal cards.</p>
<div class="scroll"><table><thead><tr><th>Test</th><th>Change</th><th>Wins / valid</th><th>WR</th><th>Limits</th><th>Paired Δ vs R0, 95% interval</th></tr></thead><tbody>"""+table+"""</tbody></table></div>
<h2>Planned contrasts</h2><table><thead><tr><th>Comparison</th><th>Paired difference</th></tr></thead><tbody>"""+comp+"""</tbody></table>
<h2>Interpretation</h2><p>Paired differences use only seeds with valid outcomes in both or all relevant configurations. Intervals are approximate and uncorrected for multiple comparisons. Matched seeds and opponents do not guarantee identical card positions or random decisions. Removed cards shorten the library. Generic bodies change stats and all abilities, not just mana production. The Thalia arms are artificial tax diagnostics with the body retained. The pilot and opponents are heuristic. No deck list was changed.</p>
<p><a href="summary.json">Summary data</a> · <a href="run.json">Configuration manifest</a></p></html>"""
    (a.run/'report.html').write_text(html,encoding='utf8')
    for k,v in result.items():
        print(k,v['counts'],f"{100*v['win_rate']:.2f}%",fmt(v['vs_R0']))
    print('CONTRASTS')
    for k,v in contrasts.items():print(k,fmt(v))

if __name__=='__main__':main()
