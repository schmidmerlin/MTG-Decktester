"""Zurgo B4: N1000 unchanged, 5 x low15 N30 screen, five N300 finalists."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import time

from . import run_targeted_shortlist as runner
from . import run_new_combat as previous
from .review_adapter import submitted
from .sideboard_preflight import check_selected_pool, load_pool
from .run_b3_presence import is_land
from tools.pool_readiness import check_pool

HERE=Path(__file__).parent
SEED=9591000000
CAP=5000
BASE_N=1000
SCREEN_N=30
FINAL_N=300


def drawn(rows, name):
    selected=[g for g in rows if name in g.get('drawn',())]
    wins=sum(g['outcome']=='win' for g in selected)
    return dict(n=len(selected),wins=wins,wr=100*wins/len(selected) if selected else None)


def valid(g):
    return g['outcome'] in runner.base.VALID


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    ref=json.loads(previous.REFERENCE.read_text())
    deck=ref['deck']
    assert len(deck)==99 and runner.base.sha(deck)==ref['deck_sha256']
    with (HERE/'results/2027-01-02-b4-targeted-shortlist-n500/card_comparison.csv').open() as f:
        import csv
        ranks=sorted((r for r in csv.DictReader(f) if r['direction']=='IN'),
                     key=lambda r:-float(r['drawn_wr']))
    ins=[r['card'] for r in ranks[:5]]
    checks=[check_selected_pool(),check_pool(runner.base.ROOT,ins,
            ['projects/zurgo/randomswap_validation.json','projects/zurgo/new_combat_validation.json'])]
    if not all(c['ready'] for c in checks):
        raise SystemExit(str(checks))
    assert len(set(ins))==5 and not set(ins)&set(deck)
    plan=dict(bracket='B4',deck=deck,deck_sha256=runner.base.sha(deck),incoming=ins,
        seed=SEED,baseline_n=BASE_N,low_count=15,screen_n=SCREEN_N,final_n=FINAL_N,
        attempt_cap=CAP,pilot='NewCombatPilot',sources=runner.base.sources(),
        method='N1000 unchanged; all 75 pairs N30, then one finalist per IN N300 '
               'on separate seeds. Drawn WR only. Screen score is incoming Drawn WR '
               'shrunk with 20 pseudo-observations at the pooled IN screen WR, '
               'minus the OUT baseline Drawn WR. Exploratory, not a causal effect.')
    if not a.execute:
        print(json.dumps(dict(incoming=ins,planned=4750,cap=CAP),ensure_ascii=False))
        return
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'manifest.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
    runner.SEED=SEED
    attempts=0
    counts=Counter()
    started=time.monotonic()
    with ProcessPoolExecutor(max_workers=a.workers,initializer=previous.init) as pool, \
            gzip.open(a.out/'games.jsonl.gz','wt') as f:
        def batch(jobs,phase):
            nonlocal attempts
            if attempts+len(jobs)>CAP:
                raise RuntimeError('5000 aggregate attempt ceiling reached')
            attempts+=len(jobs)
            result=[]
            for g in pool.map(runner.play,jobs,chunksize=1):
                g['phase']=phase
                f.write(json.dumps(g,ensure_ascii=False)+'\n')
                counts[g['outcome']]+=1
                if g['outcome']=='error':
                    f.flush()
                    raise RuntimeError(g['reason'])
                result.append(g)
            f.flush()
            return result

        refs=[]
        index=0
        while len(refs)<BASE_N:
            size=min(24,BASE_N-len(refs))
            refs.extend(g for g in batch([(None,None,i,deck) for i in range(index,index+size)],'baseline') if valid(g))
            index+=size
            if index>1100:
                raise RuntimeError('Baseline attempt budget exhausted')
        print('Baseline N1000 complete',flush=True)
        data,_=submitted()
        data.update(load_pool()[3])
        eligible=[dict(card=n,**drawn(refs,n)) for n in deck if not is_land(n,data)]
        eligible=[r for r in eligible if r['n']>=50]
        weak=sorted(eligible,key=lambda r:(r['wr'],r['card']))[:15]
        outs=[r['card'] for r in weak]
        out_wr={r['card']:r['wr'] for r in weak}
        (a.out/'low15.json').write_text(json.dumps(weak,indent=2,ensure_ascii=False)+'\n')
        primary=[g['index'] for g in refs]
        reserve=primary[500:]
        def arm(i,o,indices,phase):
            d=[i if x==o else x for x in deck]
            rows=batch([(i,o,j,d) for j in indices],phase)
            good=[g for g in rows if valid(g)]
            used=set(indices)
            for j in reserve:
                if len(good)==len(indices):
                    break
                if j not in used:
                    used.add(j)
                    g=batch([(i,o,j,d)],phase)[0]
                    if valid(g):
                        good.append(g)
            if len(good)!=len(indices):
                raise RuntimeError('Reserve exhausted for '+i+' / '+o)
            return good
        screened={}
        for i in ins:
            for o in outs:
                screened[i,o]=arm(i,o,primary[:SCREEN_N],'screen')
            print('Screened',i,flush=True)
        screen_rows=[]
        finalists=[]
        for i in ins:
            pooled=[g for o in outs for g in screened[i,o]]
            prior=drawn(pooled,i)['wr']/100
            candidates=[]
            for o in outs:
                m=drawn(screened[i,o],i)
                shrunk=100*(m['wins']+20*prior)/(m['n']+20)
                row=dict(incoming=i,outgoing=o,valid_games=SCREEN_N,
                         drawn_n=m['n'],drawn_wins=m['wins'],drawn_wr=m['wr'],
                         shrunk_drawn_wr=shrunk,out_reference_wr=out_wr[o],
                         score=shrunk-out_wr[o])
                candidates.append(row)
                screen_rows.append(row)
            finalists.append(max(candidates,key=lambda r:(r['score'],-r['out_reference_wr'],r['outgoing'])))
        (a.out/'screen.json').write_text(json.dumps(screen_rows,indent=2,ensure_ascii=False)+'\n')
        (a.out/'finalists.json').write_text(json.dumps(finalists,indent=2,ensure_ascii=False)+'\n')
        finals=[]
        for pair in finalists:
            i,o=pair['incoming'],pair['outgoing']
            rows=arm(i,o,primary[100:400],'final')
            finals.append(dict(incoming=i,outgoing=o,valid_games=len(rows),
                               **drawn(rows,i),deck_sha256=runner.base.sha([i if x==o else x for x in deck])))
            print('Final N300',i,'/',o,flush=True)
        (a.out/'final_results.json').write_text(json.dumps(finals,indent=2,ensure_ascii=False)+'\n')
    complete=dict(attempts=attempts,outcomes=dict(counts),baseline_valid=len(refs),
                  screen_valid=sum(map(len,screened.values())),final_valid=sum(x['valid_games'] for x in finals),
                  elapsed_seconds=round(time.monotonic()-started,2))
    (a.out/'complete.json').write_text(json.dumps(complete,indent=2)+'\n')
    print(complete,flush=True)


if __name__=='__main__':
    main()
