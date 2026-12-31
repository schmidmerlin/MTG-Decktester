"""Paired B4 N300 Witch comparison and the approved individual swap plan."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import signal
import traceback

from . import run_gc_explore as gc
from .witch_enchanter_rules import WitchPilot, WITCH, FELL
from .run_land_shortlist import BASE
from .run_b3_presence import summarize
from .land_metrics import include_fetches
from .run_b4_individual_grid import sha, sources
from .sideboard_preflight import check_selected_pool
from tools.pool_readiness import check_pool

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT/'projects/zurgo/experiments/b4-conqueror-swap-plan/plan.json'
ORACLE = ROOT/'projects/zurgo/experiments/b4-witch-enchanter.json'
SEED, N, MAX = 7500000000, 300, 320
VALID = {'win', 'loss', 'draw'}
DATA = None


def init():
    global DATA
    gc.init()
    gc.engine.DATA.update(json.loads(ORACLE.read_text()))
    DATA = gc.engine.DATA


def attempt(deck, i):
    try:
        signal.setitimer(signal.ITIMER_REAL, 15)
        engine = gc.engine
        cfg = engine.b4.High.default_config()
        cfg.limit = 30
        seed, seat = SEED+i, i % 4
        pod = [engine.b4.plan(seed, j)['kind'] for j in range(3)]
        class Bounded(WitchPilot):
            def add(self, *a, **kw):
                if sum(len(p.board) for p in self.players) >= 300:
                    raise TimeoutError('300 permanent board budget')
                return super().add(*a, **kw)
        t = Bounded(['pilot', *pod], seed, cfg)
        t.setup()
        t.starting_seat = seat
        t.prepare_sideboard(DATA, [engine.COMMANDER, *deck])
        result = engine.run_table(t, 'B4', seat, cfg.limit, fixture='zurgo-witch-swap')
        events = result['events']
        usage = Counter()
        for e in events:
            card = str(e.get('card', '')).split('#')[0]
            if card == WITCH and e['event'] in ('cast', 'land'):
                usage[e['event']] += 1
            if e['event'] == 'trigger_resolved' and e.get('ability') == WITCH:
                usage['etb'] += 1
        return dict(index=i, seed=seed, seat=seat, witch=dict(usage),
                    **include_fetches(summarize(result), events, seat))
    except TimeoutError as e:
        return dict(index=i, outcome='technical_limit', reason=str(e))
    except Exception:
        return dict(index=i, outcome='error', reason=traceback.format_exc())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def save(path, rows):
    with gzip.open(path, 'xt', encoding='utf8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False)+'\n')


def read(path):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        return [json.loads(l) for l in f]


def arm(job):
    name, deck, reference, out = job
    signal.signal(signal.SIGALRM, gc.engine.alarm)
    rows, pairs, refs = [], [], []
    refmap = {r['index']:r for r in reference}
    for i in range(MAX):
        if i not in refmap:
            # Extend the same seeded reference only when an arm needs a pair.
            refmap[i] = attempt(json.loads(BASE.read_text())['maindeck'], i)
            if refmap[i]['outcome'] == 'error':
                raise RuntimeError(refmap[i]['reason'])
        if refmap[i]['outcome'] not in VALID:
            continue
        r = attempt(deck, i)
        rows.append(r)
        if r['outcome'] == 'error':
            save(out/(name+'.jsonl.gz'), rows)
            raise RuntimeError(name + ': ' + r['reason'])
        if r['outcome'] in VALID:
            pairs.append((r, refmap[i]))
        if len(pairs) == N:
            break
    save(out/(name+'.jsonl.gz'), rows)
    if len(pairs) != N:
        raise RuntimeError(name + ': insufficient valid pairs')
    diffs = [int(a['outcome']=='win')-int(b['outcome']=='win') for a,b in pairs]
    d = sum(diffs)/N
    se = (sum((x-d)**2 for x in diffs)/(N-1)/N)**0.5
    metrics = {k:Counter() for k in ('drawn','played','t4','tutored')}
    for a,_ in pairs:
        for k in metrics:
            for card in set(a.get(k, ())):
                metrics[k][card+'|n'] += 1
                metrics[k][card+'|wins'] += a['outcome']=='win'
    return dict(id=name, n=N, wins=sum(a['outcome']=='win' for a,b in pairs),
                reference_wins=sum(b['outcome']=='win' for a,b in pairs),
                delta_pp=100*d, lo_pp=100*(d-1.96*se), hi_pp=100*(d+1.96*se),
                outcomes=dict(Counter(r['outcome'] for r in rows)),
                witch=dict(sum((Counter(a.get('witch',{})) for a,b in pairs), Counter())),
                metrics={k:dict(v) for k,v in metrics.items()})


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--phase', choices=('witch','planned'), required=True)
    p.add_argument('--workers', type=int, default=6)
    a=p.parse_args()
    pre=check_selected_pool()
    gcpre=check_pool(ROOT,list(json.loads((gc.POOL/'oracle.json').read_text())),
                     ['projects/zurgo/pilot_validation.json'])
    if not pre['ready'] or not gcpre['ready']:
        raise SystemExit('Preflight failed')
    cfg=json.loads(BASE.read_text()); deck=cfg['maindeck']
    plan=json.loads(PLAN.read_text())
    assert sha(deck)==cfg['deck_sha256']==plan['deck_sha256']
    assert plan['proposed_n']==N
    a.out.mkdir(parents=True,exist_ok=True)
    if a.phase=='witch':
        if (a.out/'reference.jsonl.gz').exists():
            raise SystemExit('Reference exists; refusing to overwrite')
        init()
        reference=[]
        for i in range(MAX):
            r=attempt(deck,i); reference.append(r)
            if r['outcome']=='error': raise RuntimeError(r['reason'])
            if sum(x['outcome'] in VALID for x in reference)==N: break
        save(a.out/'reference.jsonl.gz',reference)
        assert sum(x['outcome'] in VALID for x in reference)==N
        variant=[WITCH if n==FELL else n for n in deck]
        assert len(variant)==99 and variant.count(WITCH)==1
        result=arm(('witch',variant,reference,a.out))
        result.update(incoming=WITCH,outgoing=FELL)
        (a.out/'witch.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
        print('Witch complete',result['wins'],result['delta_pp'],flush=True)
    else:
        reference=read(a.out/'reference.jsonl.gz')
        jobs=[]; labels={}
        for j,v in enumerate(plan['variants']):
            changed=[v['in'] if n==v['out'] else n for n in deck]
            assert sha(changed)==v['deck_sha256'] and changed.count(v['in'])==1
            name=f'swap-{j:02d}'
            jobs.append((name,changed,reference,a.out))
            labels[name]=dict(incoming=v['in'],outgoing=v['out'])
        results=[]
        with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as pool:
            for r in pool.map(arm,jobs,chunksize=1):
                r.update(labels[r['id']]);results.append(r)
                print(r['id'],r['wins'],r['delta_pp'],flush=True)
        (a.out/'planned.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    (a.out/('manifest-'+a.phase+'.json')).write_text(json.dumps(
        dict(bracket='B4',n=N,max_attempts=MAX,seed=SEED,deck_sha256=sha(deck),
             plan_sha256=sha(plan),sources=sources(),oracle_sha256=sha(json.loads(ORACLE.read_text())),
             pairing='same seed and seat; only valid reference and variant pairs',
             limits=dict(seconds=15,board=300,turns=30)),indent=2)+'\n')


if __name__=='__main__':
    main()
