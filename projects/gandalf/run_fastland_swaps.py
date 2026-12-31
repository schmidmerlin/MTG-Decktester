"""Bounded B3 land replacements against frozen Alpha, with paired seeds."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import sqrt
from pathlib import Path

from .audit import HERE, ROOT
from .alpha_pilot import AlphaPilot
from .run_alpha_randomswap import spec, play
from .run_pool import observations
from .pool_review import legal_deck

PAIRS = [('Three Tree City','Seachrome Coast'),
         ('Mystic Monastery','Spirebluff Canal'),
         ('Path of Ancestry','Inspiring Vantage')]
N=300
SEED=28031000

def deckhash(deck):
    return hashlib.sha256(('\n'.join(deck)+'\n').encode()).hexdigest()

def replace(deck,pairs):
    out=dict(pairs)
    assert len(out)==len(pairs) and set(out)<=set(deck)
    d=[out.get(n,n) for n in deck]
    assert legal_deck(d) and 'Hall of Echoes' in d
    return d

def game_job(args):
    seed,seat,deck=args
    g=play(seed,seat,deck,'B3')
    seen=observations(g,set(deck)|{'Gandalf, Party Guest'})
    return dict(seed=seed,seat=seat,outcome=g['outcome'],round=g['round'],
                **{k:sorted(v) for k,v in seen.items()})

def paired(a,b):
    assert len(a)==len(b)
    pairs=[(x,y) for x,y in zip(a,b) if x['outcome'] in ('win','loss','draw')
           and y['outcome'] in ('win','loss','draw')]
    assert all(x['seed']==y['seed'] and x['seat']==y['seat'] for x,y in pairs)
    n=len(pairs)
    if n<2: raise ValueError('Insufficient completed pairs')
    dif=[int(y['outcome']=='win')-int(x['outcome']=='win') for x,y in pairs]
    mean=sum(dif)/n
    se=sqrt(sum((d-mean)**2 for d in dif)/(n*(n-1)))
    lo,hi=100*(mean-1.96*se),100*(mean+1.96*se)
    delta=100*mean
    # A practical, provisional screen. Not a claim of statistical significance.
    accepted=delta>=1 and lo>-3
    return dict(valid_pairs=n,excluded_pairs=len(a)-n,
      reference_wins=sum(x['outcome']=='win' for x,y in pairs),
      variant_wins=sum(y['outcome']=='win' for x,y in pairs),
      variant_only_wins=dif.count(1),reference_only_wins=dif.count(-1),
      delta_pp=delta,lo_pp=lo,hi_pp=hi,
      decision='provisional' if accepted else 'reject' if hi<0 else 'inconclusive')

def export_arm(folder,deck,rows,title):
    from .alpha_report import interval
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from render_report_shell import render_run
    from report_validation import validate_report
    folder.mkdir(parents=True,exist_ok=True)
    pilot=AlphaPilot()
    valid=[g for g in rows if g['outcome'] in ('win','loss','draw')]
    outcomes=Counter(g['outcome'] for g in rows)
    names=['Gandalf, Party Guest']+deck
    stats={n:{m:Counter() for m in ('overall','drawn','played','t4')} for n in names}
    for g in valid:
        win=int(g['outcome']=='win')
        for n in names:stats[n]['overall'].update(n=1,w=win)
        for m in ('drawn','played','t4'):
            for n in set(g[m])&set(names):
                if n=='Gandalf, Party Guest' and m in ('drawn','t4'):continue
                stats[n][m].update(n=1,w=win)
    from .repair_alpha_reports import INTERACTION
    from .strategy import RAMP
    records=[]
    for n in names:
        d=pilot.data[n]
        r=dict(bracket='B3',card=n,origin='Commander' if n==names[0] else 'Main' if n in spec()[0] else 'Testboard',
               category='Commander' if n==names[0] else 'Land' if pilot.is_land_option(n) else
               'Mana/Ramp' if n in RAMP else 'Interaction/Protection' if n in INTERACTION else 'Creature' if 'Creature' in d['type_line'].split() else 'Utility')
        for m,c in stats[n].items():
            count,w=c['n'],c['w'];lo,hi=interval(w,count)
            r.update({m+'_n':count,m+'_wins':w,m+'_wr':100*w/count if count else '',
                      m+'_lo':lo if count else '',m+'_hi':hi if count else ''})
        for k in ('n','wins','wr','lo','hi'):r['tutored_'+k]=''
        records.append(r)
    for m in ('drawn','played','t4'):
        ranked=sorted((r for r in records if r[m+'_n']>=20 and not
          (r['origin']=='Commander' and m in ('drawn','t4'))),key=lambda r:-r[m+'_wr'])
        for r in records:r[m+'_rank']=''
        prev=None
        for i,r in enumerate(ranked,1):
            if r[m+'_wr']!=prev:rank,prev=i,r[m+'_wr']
            r[m+'_rank']=rank
    for r in records:
        rs=[r[m+'_rank'] for m in ('drawn','played','t4')]
        r['rank_sum']=sum(rs) if all(rs) else ''
    with (folder/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
    (folder/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    from .strategy import RAMP
    comp=[('lands',sum(pilot.is_land_option(n) for n in deck)),
          ('ramp',sum(n in RAMP for n in deck)),
          ('creatures',sum('Creature' in pilot.data[n]['type_line'].split() for n in deck))]
    wr=100*outcomes.get('win',0)/len(valid) if valid else ''
    with (folder/'composition.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['bracket','metric','count','n','wr'])
        w.writerows(('B3',k,v,len(valid),wr) for k,v in comp)
    summary=dict(games=len(rows),valid=len(valid),outcomes=outcomes,
       technical_limits=outcomes.get('limit',0),unmeasured_metrics=['tutored'],
       report_title=title,description=f'{len(rows)} games, {len(valid)} valid. Limits excluded. Tutor access unmeasured. Rank minimum N=20.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (folder/'run.json').write_text(json.dumps(dict(deck=deck,deck_sha256=deckhash(deck),
       first_seed=rows[0]['seed'],games=len(rows),seat='index % 4'),indent=2)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(deck=deck),indent=2)+'\n')
    (folder/'report.html').write_text(render_run(folder,'B3',title,summary['description']))
    validate_report(folder,names,bracket='B3')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--execute',action='store_true')
    a=ap.parse_args()
    deck,_,lands,_,_=spec()
    assert all(i in lands for _,i in PAIRS)
    assert all(o in deck and 'Fetch' not in o for o,_ in PAIRS)
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+[i for _,i in PAIRS]+['Gandalf, Party Guest'],[
      'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
      'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/alpha/validation.json'])
    if not gate['ready']:raise RuntimeError(gate)
    if not a.execute:
        print(json.dumps(dict(pairs=PAIRS,planned_max_games=6*N,gate=gate),indent=2));return
    a.out.mkdir(parents=True,exist_ok=False)
    def run_arm(pool,main,seed):
        return list(pool.map(game_job,[(seed+i,i%4,main) for i in range(N)],chunksize=5))
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        arms={'alpha':run_arm(pool,deck,SEED)}
        comparisons=[]
        for j,pair in enumerate(PAIRS,1):
            key='swap'+str(j)
            arms[key]=run_arm(pool,replace(deck,[pair]),SEED)
            result=paired(arms['alpha'],arms[key])
            comparisons.append(dict(out=pair[0],incoming=pair[1],arm=key,**result))
            print(key,result,flush=True)
        selected=[(x['out'],x['incoming']) for x in comparisons if x['decision']=='provisional']
        combination=None
        if selected:
            arms['confirm-alpha']=run_arm(pool,deck,SEED+10000)
            arms['combination']=run_arm(pool,replace(deck,selected),SEED+10000)
            combination=paired(arms['confirm-alpha'],arms['combination'])
            print('combination',combination,flush=True)
    final=bool(combination and combination['decision']=='provisional')
    result=dict(bracket='B3',reference_sha256=deckhash(deck),pairs=PAIRS,
      comparisons=comparisons,selected=selected,combination=combination,
      conditional_approval=final,actual_games=sum(map(len,arms.values())),
      planned_max_games=6*N,seed=SEED,confirmation_seed=SEED+10000,
      rule='Paired delta >= 1 pp and 95% normal interval lower bound > -3 pp; provisional only.',
      protected=['Hall of Echoes'],limits='Limits excluded pairwise; draws valid nonwins.')
    (a.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for arm,rows in arms.items():
            for row in rows:f.write(json.dumps(dict(arm=arm,**row),separators=(',',':'))+'\n')
    for arm,rows in arms.items():
        d=replace(deck,[PAIRS[int(arm[-1])-1]]) if arm.startswith('swap') else replace(deck,selected) if arm=='combination' else deck
        export_arm(a.out/arm,d,rows,'Gandalf B3 · '+arm)
    if final:
        (a.out/'beta-deck.txt').write_text('[Commander]\n1 Gandalf, Party Guest\n\n[Maindeck]\n'+
          ''.join('1 '+n+'\n' for n in replace(deck,selected))+'\n[Testboard]\n\n[Excluded]\n')
if __name__=='__main__':main()
