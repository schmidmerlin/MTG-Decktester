"""Sequential provisional Zurgo swaps, N500 per step.

The user's WR Drawn preference is used below N800. Carry-forward decisions
are provisional test references and never edit the main deck.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import time

from . import run_targeted_shortlist as runner
from . import run_new_combat as previous
from .run_low15_pairs import drawn, valid
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

HERE=Path(__file__).parent
OLD=HERE/'results/2027-01-02-b4-low15-pairs'
FRESH=9602000000
HOLDOUT=9603000000
CAP=5000


def play_seed(job):
    seed,index,inc,out,deck=job
    runner.SEED=seed
    return runner.play((inc,out,index,deck))


def read_games():
    with gzip.open(OLD/'games.jsonl.gz','rt') as f:
        return [g for g in map(json.loads,f) if valid(g)]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--resume',action='store_true')
    a=p.parse_args()
    plan=json.loads((OLD/'manifest.json').read_text())
    deck=plan['deck']
    finals=json.loads((OLD/'final_results.json').read_text())
    finals.sort(key=lambda r:-r['wr'])
    ins=[r['incoming'] for r in finals]
    checks=[check_selected_pool(),check_pool(runner.base.ROOT,ins,
            ['projects/zurgo/randomswap_validation.json','projects/zurgo/new_combat_validation.json'])]
    if not all(c['ready'] for c in checks):
        raise SystemExit(str(checks))
    old_sources=plan['sources']
    current=runner.base.sources()
    assert all(current.get(k)==v for k,v in old_sources.items()), 'Source versions changed; extension invalid'
    assert runner.base.sha(deck)==plan['deck_sha256'] and len(deck)==99
    screen=json.loads((OLD/'screen.json').read_text())
    history=read_games()
    first=finals[0]
    old_variant=[g for g in history if g['phase']=='final' and
                 g['incoming']==first['incoming'] and g['outgoing']==first['outgoing']]
    old_ref={g['index']:g for g in history if g['phase']=='baseline'}
    assert len(old_variant)==300 and len({g['index'] for g in old_variant})==300
    old_baseline=[old_ref[g['index']] for g in old_variant]
    assert all(g['seed']==h['seed'] and g['seat']==h['seat'] for g,h in zip(old_variant,old_baseline))
    if not a.execute:
        print('Order:',[(r['incoming'],r['outgoing']) for r in finals])
        print('Reuse 300 compatible first-pair games; extend to 500, then sequential N500. Cap 5000.')
        return
    partial=[]
    if a.resume:
        with gzip.open(a.out/'new_games.jsonl.gz','rt') as f:
            partial=list(map(json.loads,f))
        assert partial and all(g['phase'] in ('reference_extension','reference_reserve','first_extension')
                               for g in partial)
    else:
        a.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',original_deck=deck,original_sha256=runner.base.sha(deck),
        order=[r['incoming'] for r in finals],prior_pairs=finals,source=str(OLD.relative_to(runner.base.ROOT)),
        target=500,attempt_cap=CAP,fresh_seed=FRESH,holdout_seed=HOLDOUT,sources=current,
        resumed_reference_attempts=len(partial),
        rule='Carry provisionally when IN WR Drawn exceeds OUT WR Drawn in current reference '
             'with at least 50 drawn observations on both. No permanent deck changes. '
             'If an OUT slot was already removed, use the next available prior screen score. '
             'Deck WR below N800 is not used. First pair extends compatible N300 by 200.')
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    attempts=len(partial)
    counts=Counter(g['outcome'] for g in partial)
    started=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=previous.init) as pool, \
            gzip.open(a.out/'new_games.jsonl.gz','at' if a.resume else 'wt') as f:
        def batch(jobs,phase):
            nonlocal attempts
            if attempts+len(jobs)>CAP:
                raise RuntimeError('Aggregate attempt cap reached')
            attempts+=len(jobs)
            rows=[]
            for g in pool.map(play_seed,jobs,chunksize=1):
                g['phase']=phase
                f.write(json.dumps(g,ensure_ascii=False)+'\n')
                counts[g['outcome']]+=1
                if g['outcome']=='error':
                    f.flush()
                    raise RuntimeError(g['reason'])
                rows.append(g)
            f.flush()
            return rows

        spare=max([1000]+[g['index'] for g in partial if g['seed']-g['index']==FRESH])
        def fresh_key():
            nonlocal spare
            spare+=1
            return FRESH,spare

        def simulate(d,keys,inc,out,phase):
            return batch([(s,i,inc,out,d) for s,i in keys],phase)

        old_keys=[(g['seed']-g['index'],g['index']) for g in old_variant]
        new_keys=[(FRESH,j) for j in range(200)]
        if partial:
            orig_new=[g for g in partial if g['phase']=='reference_extension']
            reserves=[g for g in partial if g['phase']=='reference_reserve']
            assert len(orig_new)==200
        else:
            orig_new=simulate(deck,new_keys,None,None,'reference_extension')
            reserves=[]
        for j,g in enumerate(orig_new):
            while not valid(g):
                if reserves:
                    g=reserves.pop(0)
                    new_keys[j]=(g['seed']-g['index'],g['index'])
                else:
                    new_keys[j]=fresh_key()
                    g=simulate(deck,[new_keys[j]],None,None,'reference_reserve')[0]
            orig_new[j]=g
        keys=old_keys+new_keys
        reference=old_baseline+orig_new
        current_deck=list(deck)
        steps=[]
        for step,r in enumerate(finals):
            inc=r['incoming']
            out=r['outgoing']
            if out not in current_deck:
                choices=sorted((s for s in screen if s['incoming']==inc and
                                s['outgoing'] in current_deck),
                               key=lambda s:(-s['score'],s['outgoing']))
                if not choices:
                    raise RuntimeError('No available OUT for '+inc)
                out=choices[0]['outgoing']
            if inc in current_deck:
                raise RuntimeError('Duplicate IN '+inc)
            before=list(current_deck)
            candidate=[inc if x==out else x for x in before]
            if step==0:
                assert out==first['outgoing'] and before==deck
                cached={(g['seed']-g['index'],g['index']):g for g in partial
                        if g['phase']=='first_extension'}
                ext=[]
                for k in new_keys:
                    ext.append(cached[k] if k in cached else
                               simulate(candidate,[k],inc,out,'first_extension_reserve')[0])
                trial=old_variant+ext
            else:
                trial=simulate(candidate,keys,inc,out,'step_'+str(step+1))
            for j,g in enumerate(trial):
                while not valid(g):
                    k=fresh_key()
                    h=simulate(before,[k],None,None,'reference_reserve')[0]
                    t=simulate(candidate,[k],inc,out,'trial_reserve')[0]
                    if valid(h) and valid(t):
                        keys[j],reference[j],g=k,h,t
                trial[j]=g
            assert len(trial)==len(reference)==500
            a_in,a_out=drawn(trial,inc),drawn(reference,out)
            carry=(a_in['n']>=50 and a_out['n']>=50 and a_in['wr']>a_out['wr'])
            steps.append(dict(step=step+1,incoming=inc,outgoing=out,
                original_outgoing=r['outgoing'],reference_sha256=runner.base.sha(before),
                trial_sha256=runner.base.sha(candidate),incoming_drawn=a_in,
                outgoing_drawn=a_out,decision='provisional' if carry else 'not_carried',
                reference_deck=before,trial_deck=candidate))
            (a.out/'steps.json').write_text(json.dumps(steps,indent=2,ensure_ascii=False)+'\n')
            if carry:
                reference=trial
                current_deck=candidate
            print(step+1,inc,'/',out,steps[-1]['decision'],flush=True)
        holdkeys=[(HOLDOUT,j) for j in range(500)]
        original=simulate(deck,holdkeys,None,None,'holdout_original')
        combined=simulate(current_deck,holdkeys,None,None,'holdout_combined') if current_deck!=deck else list(original)
        for j in range(500):
            while not (valid(original[j]) and valid(combined[j])):
                k=fresh_key()
                x=simulate(deck,[k],None,None,'holdout_reserve_original')[0]
                y=simulate(current_deck,[k],None,None,'holdout_reserve_combined')[0]
                if valid(x) and valid(y):
                    original[j],combined[j]=x,y
        hold=dict(games=500,changes=[dict(incoming=s['incoming'],outgoing=s['outgoing'])
                    for s in steps if s['decision']=='provisional'],
                  deck=current_deck,deck_sha256=runner.base.sha(current_deck),
                  card_drawn={n:drawn(combined,n) for n in current_deck},
                  original_card_drawn={n:drawn(original,n) for n in deck},
                  note='Fresh holdout; deck WR is not a decision metric below N800.')
        (a.out/'holdout.json').write_text(json.dumps(hold,indent=2,ensure_ascii=False)+'\n')
    complete=dict(new_attempts=attempts,reused_valid=300,outcomes=dict(counts),
                  elapsed_seconds=round(time.monotonic()-started,2))
    (a.out/'complete.json').write_text(json.dumps(complete,indent=2)+'\n')
    print(complete,flush=True)


if __name__=='__main__':
    main()
