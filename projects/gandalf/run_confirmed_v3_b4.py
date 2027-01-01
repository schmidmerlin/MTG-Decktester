"""Confirmed V3 fixed baseline against B4 opponents, 1,000 games."""
import argparse
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .audit import HERE, ROOT
from .alpha_pilot import AlphaPilot
from .run_fixed_b4 import GandalfB4
from .run_confirmed_v3 import main_deck, SEED
from .run_fixed_baseline import report
from .run_pool import observations
from .render_fixed_baseline import render
import b4


class ConfirmedV3B4(GandalfB4, AlphaPilot):
    """Use the V3 Alpha pilot with the existing B4 opponent routing."""


def game(seed, seat, main):
    cfg = b4.High.default_config()
    pod = [b4.plan(seed, i)['kind'] for i in range(3)]
    t = ConfirmedV3B4(['pilot', *pod], seed=seed, config=cfg)
    t.setup()
    t.load_deck(main)
    order = [(j-seat) % 4 for j in range(4)]
    for rnd in range(1, cfg.limit+1):
        t.round = rnd
        t.begin_round()
        for i in order:
            if i not in t.live():
                continue
            t.phase = 'main'
            if i == 0:
                t.own_turn()
                while 0 in t.extra_turns and t.winner is None:
                    t.extra_turns.remove(0)
                    t.own_turn()
            else:
                t.start(i)
                t.develop(i)
                t.check()
                if t.winner is None:
                    t.combat(i)
                if t.postcombat and t.winner is None and i in t.live():
                    t.phase = 'post'
                    t.develop(i)
            t.check()
            t.finish()
            if t.winner is not None:
                break
        if t.winner is not None:
            break
    return dict(outcome={None:'limit', -1:'draw', 0:'win'}.get(t.winner,'loss'),
                round=t.round, events=t.log)


def batch(args):
    start, end, seed, main = args
    rows = []
    for i in range(start, end):
        g = game(seed+i, i % 4, main)
        seen = observations(g, set(main) | {'Gandalf, Party Guest'})
        rows.append(dict(seed=seed+i, seat=i%4, outcome=g['outcome'], round=g['round'],
                         **{k:sorted(v) for k,v in seen.items()}))
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--execute', action='store_true')
    p.add_argument('--out', type=Path, default=HERE/'results/confirmed-v3-b4-n1000')
    p.add_argument('--workers', type=int, default=6)
    a = p.parse_args()
    deck = main_deck()
    assert deck == json.loads((HERE/'results/confirmed-v3-b3-n1000/manifest.json').read_text())['deck']
    if not a.execute:
        print('Preview: B4 N1000, confirmed V3, seed', SEED)
        return
    from tools.pool_readiness import check_pool
    gate = check_pool(ROOT, deck+['Gandalf, Party Guest'], [
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json','projects/gandalf/confirmed_v3/validation.json'])
    if not gate['ready']:
        raise RuntimeError(str(gate))
    a.out.mkdir(parents=True, exist_ok=False)
    files = [HERE/'run_confirmed_v3_b4.py', HERE/'run_fixed_b4.py', HERE/'alpha_pilot.py',
             HERE/'confirmed_v3/manifest.json', HERE/'confirmed_v3/validation.json']
    manifest = dict(bracket='B4', version='confirmed_v3', games=1000, seed_start=SEED,
                    seat='i % 4', pilot='ConfirmedV3B4 (AlphaPilot + B4 opponent routing)',
                    opponents='Lab b4.High', main=deck, swaps_during_test=False,
                    source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
                    lab_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                        for f in (ROOT/'baseline_v06/Lab').glob('*.py')})
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    jobs = [(i,min(i+25,1000),SEED,deck) for i in range(0,1000,25)]
    rows = []
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        for result in pool.map(batch,jobs):
            rows.extend(result)
            print(f'{len(rows)}/1000',flush=True)
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for r in rows:
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    report(a.out, rows, deck)
    render(a.out)
    for name in ('summary.json','selection.json'):
        f=a.out/name
        s=json.loads(f.read_text())
        s['bracket']='B4'
        if name=='summary.json':
            s['version']='confirmed_v3'
            s.pop('swaps',None)
        f.write_text(json.dumps(s,indent=2)+'\n')
    f=a.out/'report.html'
    f.write_text(f.read_text().replace('Gandalf B3','Gandalf B4'))
    print((a.out/'summary.json').read_text()[:250],flush=True)


if __name__=='__main__':
    main()
