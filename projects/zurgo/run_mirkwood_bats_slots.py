"""Matched B4 N300 comparisons of Mirkwood Bats against ten other slots."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import signal
import traceback

from . import run_current_main_n500 as base
from .run_warren_timing_comparison import bootstrap_difference
from .build_standard_reports import interval
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

REFERENCE=base.ROOT/'projects/zurgo/results/2027-01-02-b4-current-n500'
N=300
CARD='Mirkwood Bats'


def plan():
    deck=json.loads(base.BASE.read_text())['maindeck']
    with (REFERENCE/'cards.csv').open() as f:
        rows=list(csv.DictReader(f))
    eligible=[r for r in rows if r['card'] in deck and r['category'] not in ('Land','Commander')
              and r['drawn_wr'] and int(r['drawn_n'])>=20]
    protected={r['card'] for r in sorted(eligible,key=lambda r:(-float(r['drawn_wr']),r['card']))[:20]}
    protected.update(["Teferi's Protection",'Gamble','Warren Soultrader'])
    cuts=[r['card'] for r in sorted(eligible,key=lambda r:(float(r['drawn_wr']),r['card']))
          if r['card'] not in protected][:10]
    assert len(cuts)==10 and CARD not in deck and base.sha(deck)==json.loads(base.BASE.read_text())['deck_sha256']
    with gzip.open(REFERENCE/'games.jsonl.gz','rt') as f:
        games=[g for g in map(json.loads,f) if g['outcome'] in base.VALID]
    assert len(games)==500
    return deck,cuts,protected,games


def play(job):
    cut, index, seed, seat, deck=job
    try:
        signal.setitimer(signal.ITIMER_REAL,15)
        engine=base.gc.engine
        cfg=engine.b4.High.default_config();cfg.limit=30
        pod=[engine.b4.plan(seed,j)['kind'] for j in range(3)]
        class Bounded(base.TutorPilot):
            def add(self,*a,**kw):
                if sum(len(p.board) for p in self.players)>=300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a,**kw)
        t=Bounded(['pilot',*pod],seed,cfg);t.setup();t.starting_seat=seat
        t.prepare_sideboard(engine.DATA,[engine.COMMANDER,*deck])
        result=engine.run_table(t,'B4',seat,cfg.limit,fixture='zurgo-b4-current-main-n500')
        events=result['events']
        triggers=sum(e['event']=='trigger_resolved' and e.get('ability')==CARD for e in events)
        return dict(cut=cut,index=index,seed=seed,seat=seat,bats_triggers=triggers,
                    **base.include_fetches(base.summarize(result),events,seat))
    except TimeoutError as exc:
        return dict(cut=cut,index=index,seed=seed,seat=seat,outcome='technical_limit',reason=str(exc))
    except Exception:
        return dict(cut=cut,index=index,seed=seed,seat=seat,outcome='error',reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--execute',action='store_true')
    args=p.parse_args()
    deck,cuts,protected,baseline=plan()
    pre=check_pool(base.ROOT,[CARD],['projects/zurgo/pilot_validation.json'])
    if not pre['ready']: raise SystemExit(str(pre))
    if not args.execute:
        print('N300 per slot, 10 slots:',cuts);return
    args.out.mkdir(parents=True,exist_ok=False)
    manifest=dict(bracket='B4',target_pairs_per_slot=N,maximum_attempts_per_slot=len(baseline),
      reference=str(REFERENCE.relative_to(base.ROOT)),deck=deck,deck_sha256=base.sha(deck),
      commander='Zurgo Stormrender',incoming=CARD,cuts=cuts,protected=sorted(protected),
      sources=base.sources(),turn_limit=30,seconds_per_game=15,board_limit=300,
      method='One-for-one swaps against lowest eligible Drawn WR, matched to published baseline by seed and seat. Top 20 and explicit protected cards excluded; Warren excluded after prior comparison.')
    (args.out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    decks={}
    for cut in cuts:
        d=deck.copy();d[d.index(cut)]=CARD;decks[cut]=d
    all_results={c:[] for c in cuts}
    cursor={c:0 for c in cuts}
    valid={c:[] for c in cuts}
    with ProcessPoolExecutor(max_workers=args.workers,initializer=base.init) as pool, gzip.open(args.out/'games.jsonl.gz','wt') as f:
        while any(len(valid[c])<N for c in cuts):
            jobs=[]
            for c in cuts:
                count=min(N-len(valid[c]),len(baseline)-cursor[c])
                if len(valid[c])<N and count<=0:raise RuntimeError('Baseline seed budget exhausted')
                for g in baseline[cursor[c]:cursor[c]+count]:
                    jobs.append((c,g['index'],g['seed'],g['seat'],decks[c]))
                cursor[c]+=count
            for r in pool.map(play,jobs,chunksize=1):
                f.write(json.dumps(r,ensure_ascii=False)+'\n')
                c=r['cut'];all_results[c].append(r)
                if r['outcome']=='error':raise RuntimeError(r['reason'])
                if r['outcome'] in base.VALID:valid[c].append(r)
            f.flush()
            print('Valid pairs per slot:',[len(valid[c]) for c in cuts],flush=True)
    by_index={g['index']:g for g in baseline}
    summary=[]
    for c in cuts:
        pairs=[(by_index[g['index']],g) for g in valid[c]]
        a=sum(x['outcome']=='win' for x,y in pairs);b=sum(y['outcome']=='win' for x,y in pairs)
        row=dict(cut=c,n=N,attempts=len(all_results[c]),baseline_wins=a,variant_wins=b,
          baseline_wr=100*a/N,variant_wr=100*b/N,difference_pp=round(100*(b-a)/N,2),
          paired_95_pp=bootstrap_difference(pairs),outcomes=dict(Counter(g['outcome'] for g in all_results[c])),
          bats_triggers=sum(g.get('bats_triggers',0) for x,g in pairs),metrics={})
        for label,card,gs in [('cut',c,[x for x,y in pairs]),('bats',CARD,[y for x,y in pairs])]:
            for metric in ('drawn','played','t4'):
                subset=[g for g in gs if card in g.get(metric,[])]
                w=sum(g['outcome']=='win' for g in subset)
                row['metrics'][label+'_'+metric]=dict(n=len(subset),wins=w,wr=100*w/len(subset) if subset else None)
        summary.append(row)
    (args.out/'comparison.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps([(r['cut'],r['difference_pp']) for r in summary]),flush=True)


if __name__=='__main__':main()
