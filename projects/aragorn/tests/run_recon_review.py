"""Paired old/new Reconnaissance pilot comparison for Aragorn B4."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import signal
import traceback

import run_package_controls as base

ARMS={'R0':('R0',True),'A2_old':('A2',False),'A2_new':('A2',True),
      'D1_old':('D1',False),'D1_new':('D1',True)}

def play(job):
    arm,index=job
    deck_key,enabled=ARMS[arm]
    seed=31100000+8*(index//4)+index%4
    pod=random.Random(32100000+index).choices(list(base.PLANS),
                    weights=[v[0] for v in base.PLANS.values()],k=3)
    deck=base.deck_for(deck_key)
    base.bridge.MAIN_DECK=deck
    base.bridge.Hero.scenario_deck=deck
    signal.signal(signal.SIGALRM,base.timeout);signal.alarm(15)
    try:
        t=base.TaxTable(seed,pod,True,True)
        t.g.recon_enabled=enabled
        t.stop_on_pilot_loss=True
        t.roundtrip()
        out='win' if t.winner==0 else 'loss' if t.winner not in (None,-1) else 'draw' if t.winner==-1 else 'limit'
        return dict(arm=arm,index=index,seed=seed,pod=pod,outcome=out,round=t.round,
                    cast_recon=any(n=='Reconnaissance' for _,n in t.g.cast_log),
                    metrics=dict(getattr(t.g,'recon_metrics',{})))
    except TimeoutError:
        return dict(arm=arm,index=index,seed=seed,outcome='limit',reason='timeout')
    except Exception as exc:
        if 'BoardBudgetExceeded' in str(exc):
            return dict(arm=arm,index=index,seed=seed,outcome='limit',reason='board_budget')
        return dict(arm=arm,index=index,seed=seed,outcome='error',error=traceback.format_exc())
    finally:signal.alarm(0)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--games',type=int,default=600)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    if a.games<1 or not 1<=a.workers<=8:p.error('invalid settings')
    if not a.execute:print(ARMS);return
    a.out.mkdir(parents=True,exist_ok=False)
    cfg=dict(status='running',games_per_arm=a.games,arms=ARMS,bracket='B4',
             seed='31100000 + 8*(index//4) + index%4',
             pod='weighted PLANS, random.Random(32100000 + index)',
             runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    def save():(a.out/'run.json').write_text(json.dumps(cfg,indent=2)+'\n')
    save()
    counts={k:Counter() for k in ARMS}
    try:
        with gzip.open(a.out/'games.jsonl.gz','xt',encoding='utf8') as f,Pool(a.workers) as pool:
            for arm in ARMS:
                for r in pool.imap(play,((arm,i) for i in range(a.games)),chunksize=2):
                    f.write(json.dumps(r,separators=(',',':'))+'\n')
                    counts[arm][r['outcome']]+=1
                    if r['outcome']=='error':raise RuntimeError(r['error'])
                f.flush();print(arm,dict(counts[arm]),flush=True)
                cfg['counts']={k:dict(v) for k,v in counts.items()};save()
        cfg['status']='finished'
    except BaseException:
        cfg['status']='interrupted';raise
    finally:save()

if __name__=='__main__':main()
