"""Gandalf B3: six fetches versus two common land cuts, paired with Alpha."""
import argparse
import csv
import gzip
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from html import escape
from pathlib import Path

from .audit import HERE, ROOT
from .alpha_pilot import AlphaPilot
from .alpha_report import interval
from .run_alpha_randomswap import spec, play
from .run_fastland_swaps import replace, paired, deckhash
from .run_pool import observations

FETCHES=['Polluted Delta','Misty Rainforest','Bloodstained Mire','Wooded Foothills',
         'Marsh Flats','Windswept Heath']
CUTS=['Three Tree City','Mystic Monastery']
N=300
SEED=29031000

def job(args):
    seed,seat,deck=args
    g=play(seed,seat,deck,'B3')
    seen=observations(g,set(deck)|{'Gandalf, Party Guest'})
    fetch=[dict(card=e['card'],target=e['target'],turn=e.get('own_turn'))
           for e in g['events'] if e['event']=='fetch' and 'target' in e]
    return dict(seed=seed,seat=seat,outcome=g['outcome'],round=g['round'],fetch=fetch,
                **{k:sorted(v) for k,v in seen.items()})

def metrics(arms,decks,cardnames):
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4')} for n in cardnames}
    for arm,games in arms.items():
        present=set(decks[arm])|{'Gandalf, Party Guest'}
        for g in games:
            if g['outcome'] not in ('win','loss','draw'):continue
            win=int(g['outcome']=='win')
            for n in present:stats[n]['overall'].update(n=1,w=win)
            for m in ('drawn','played','t4'):
                for n in set(g[m])&present:
                    if n=='Gandalf, Party Guest' and m in ('drawn','t4'):continue
                    stats[n][m].update(n=1,w=win)
    return stats

def write_cards(folder,arms,decks,base):
    pilot=AlphaPilot()
    names=['Gandalf, Party Guest']+base+FETCHES
    pooled=metrics(arms,decks,names)
    from .repair_alpha_reports import INTERACTION
    from .strategy import RAMP
    def rows(stats):
        result=[]
        for n in names:
            d=pilot.data[n];typ=d['type_line'].split()
            cat=('Commander' if n=='Gandalf, Party Guest' else 'Land' if pilot.is_land_option(n)
                 else 'Mana/Ramp' if n in RAMP else 'Interaction/Protection' if n in INTERACTION
                 else 'Creature' if 'Creature' in typ else 'Utility')
            r=dict(bracket='B3',card=n,origin='Commander' if n=='Gandalf, Party Guest' else
                   'Main' if n in base else 'Testboard',category=cat)
            for m,c in stats[n].items():
                count,w=c['n'],c['w'];lo,hi=interval(w,count)
                r.update({m+'_n':count,m+'_wins':w,m+'_wr':100*w/count if count else '',
                          m+'_lo':lo if count else '',m+'_hi':hi if count else ''})
            for k in ('n','wins','wr','lo','hi'):r['tutored_'+k]=''
            result.append(r)
        for m in ('drawn','played','t4'):
            eligible=sorted((r for r in result if r[m+'_n']>=20 and not
                             (r['origin']=='Commander' and m in ('drawn','t4'))),
                             key=lambda r:r[m+'_wins']/r[m+'_n'],reverse=True)
            for r in result:r[m+'_rank']=''
            prev=None
            for i,r in enumerate(eligible,1):
                v=r[m+'_wins']/r[m+'_n']
                if v!=prev:rank,prev=i,v
                r[m+'_rank']=rank
        for r in result:
            v=[r[m+'_rank'] for m in ('drawn','played','t4')]
            r['rank_sum']=sum(v) if all(v) else ''
        return result
    pooled_rows=rows(pooled)
    def save(path,rs):
        with path.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
    save(folder/'cards.csv',pooled_rows)
    armrows=[]
    for arm,games in arms.items():
        for r in rows(metrics({arm:games},{arm:decks[arm]},names)):
            armrows.append(dict(arm=arm,**r))
    save(folder/'arm_cards.csv',armrows)
    return pooled_rows

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--execute',action='store_true')
    a=ap.parse_args()
    base,_,lands,_,landcuts=spec()
    assert set(FETCHES)<=set(lands) and set(CUTS)<=set(landcuts)
    decks={'alpha':base}
    comparisons=[]
    for cut in CUTS:
        for n in FETCHES:decks[f'{n} / {cut}']=replace(base,[(cut,n)])
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,base+FETCHES+['Gandalf, Party Guest'],[
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/alpha/validation.json'])
    if not gate['ready']:raise RuntimeError(gate)
    if not a.execute:
        print(json.dumps(dict(arms=list(decks),planned_games=N*len(decks),gate=gate),indent=2));return
    a.out.mkdir(parents=True,exist_ok=False)
    arms={}
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        for arm,deck in decks.items():
            arms[arm]=list(pool.map(job,[(SEED+i,i%4,deck) for i in range(N)],chunksize=5))
            print(arm,Counter(g['outcome'] for g in arms[arm]),flush=True)
            if arm!='alpha':
                n,cut=arm.split(' / ')
                comparisons.append(dict(incoming=n,out=cut,arm=arm,**paired(arms['alpha'],arms[arm])))
    targets={}
    for arm,games in arms.items():
        c=Counter()
        for g in games:
            if g['outcome'] not in ('win','loss','draw'):continue
            for f in g['fetch']:
                if arm!='alpha' and f['card']==arm.split(' / ')[0]:
                    c[f['target']]+=1
        if c:targets[arm]=dict(c)
    result=dict(bracket='B3',games_per_arm=N,actual_games=sum(map(len,arms.values())),
       planned_games=N*len(decks),seed=SEED,reference_sha256=deckhash(base),
       deck_sha256={k:deckhash(v) for k,v in decks.items()},cuts=CUTS,fetches=FETCHES,
       protected=['Hall of Echoes'],comparisons=comparisons,fetch_targets=targets,
       rule='Exploratory paired difference vs Alpha; no automatic deck changes. Limits excluded pairwise.',
       limitations=['Two separate cuts, no combined fetch configuration tested.',
         'Shared seeds and seats; outcomes may diverge after decisions. 95% normal intervals are approximate.',
         'No multiple-comparison adjustment. Tutor access not collected.'])
    (a.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for arm,rows in arms.items():
            for row in rows:f.write(json.dumps(dict(arm=arm,**row),separators=(',',':'))+'\n')
    rows=write_cards(a.out,arms,decks,base)
    (a.out/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (a.out/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    (a.out/'selection.json').write_text(json.dumps(dict(decks=decks),indent=2)+'\n')
    summary=dict(games=result['actual_games'],valid=sum(g['outcome'] in ('win','loss','draw') for gs in arms.values() for g in gs),
      outcomes=Counter(g['outcome'] for gs in arms.values() for g in gs),technical_limits=0,
      unmeasured_metrics=['tutored'],report_title='Gandalf B3 · Fetch retest',
      description='Pooled card metrics across 13 arms, only games with the card in the starting deck. Paired comparisons are in the overview.',
      metric_schema='tutor-draw-separate-board-played-v2')
    summary['technical_limits']=summary['outcomes'].get('limit',0)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (a.out/'run.json').write_text(json.dumps(dict(seed=SEED,games_per_arm=N,deck_sha256=result['deck_sha256'],
        pilot='AlphaPilot',opponents='B3 balanced',seat='index % 4'),indent=2)+'\n')
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    from report_validation import validate_report
    page=render_run(a.out,'B3')
    page=page.replace('<h1>', '<h1>',1).replace('<p><a href="run.json">','<p><a href="overview.html">Fetch comparison</a> · <a href="arm_cards.csv">Per-arm cards</a> · <a href="comparison.json">Paired results</a> · <a href="run.json">')
    # Always expose the overview even if the template link ordering changes.
    page=page.replace('</h1>','</h1><p><a href="overview.html">Fetch comparison and per-arm data</a></p>',1)
    (a.out/'report.html').write_text(page)
    validate_report(a.out,['Gandalf, Party Guest']+base+FETCHES,bracket='B3')
    overview(result,rows,a.out)

def overview(result,rows,folder):
    by={r['card']:r for r in rows}
    body=[]
    for c in result['comparisons']:
        r=by[c['incoming']]
        body.append('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in
          [c['incoming'],c['out'],c['valid_pairs'],f"{c['reference_wins']}/{c['valid_pairs']}",
           f"{c['variant_wins']}/{c['valid_pairs']}",f"{c['delta_pp']:+.2f}",
           f"[{c['lo_pp']:+.2f}, {c['hi_pp']:+.2f}]"] )+'</tr>')
    metrics_rows=[]
    for n in FETCHES:
        r=by[n]
        metrics_rows.append('<tr><td>'+escape(n)+'</td>'+''.join(
          f"<td>{r[m+'_wr']:.1f}% ({r[m+'_n']})</td>" if r[m+'_n'] else '<td>—</td>'
          for m in ('drawn','played','t4'))+'</tr>')
    page='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Gandalf B3 Fetch-Retest</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:16px system-ui;margin:24px;color:#17202a}td,th{border:1px solid #bbb;padding:8px}table{border-collapse:collapse}th{background:#263849;color:white}p{max-width:1000px}</style>
<h1>Gandalf B3 · Fetch-Retest</h1><p>3’900 Partien, sechs Fetchlands gegen zwei Cuts. Alpha und Hall of Echoes bleiben unverändert. 300 Partien je Arm, gepaarte Seeds und Sitze. Keine automatische Übernahme.</p>
<p><a href="report.html">Alle Kartenmetriken</a> · <a href="arm_cards.csv">Karten pro Arm</a> · <a href="comparison.json">Vergleiche und Fetch-Ziele</a></p>
<table><thead><tr><th>IN</th><th>OUT</th><th>N Paare</th><th>Alpha Siege</th><th>Variantensiege</th><th>Δ pp</th><th>95% Intervall pp</th></tr></thead><tbody>'''
    page+=''.join(body)+'''</tbody></table><h2>Kartenwerte über alle Testarme</h2><p>Nur Partien mit der jeweiligen Karte im Startdeck. Fetch-Ziele zählen ebenfalls bei Drawn, Played und T4.</p>
<table><thead><tr><th>Card</th><th>Drawn</th><th>Played</th><th>T4</th></tr></thead><tbody>'''
    page+=''.join(metrics_rows)+'''</tbody></table><p>Polluted Delta und Misty Rainforest haben in Alpha dieselben verfügbaren Ziele, ebenso die Mountain- und Plains-Paare. Die Fetch-Auswahl hängt vom Pilot ab. Kleine Differenzen sind unsicher. Keine Kombination wurde getestet.</p>
<h2>Nächste Schritte</h2><p>1. Alpha behalten, falls kein stabiler Vorteil entsteht. 2. Bei klaren Signalen eine Kombination mit frischen Seeds prüfen. 3. Fetch-Ziele und verbleibende Bibliothek vor einer Änderung prüfen.</p></html>'''
    (folder/'overview.html').write_text(page)
if __name__=='__main__':main()
