"""Paired B4 single-swap matrix with resumable per-chunk results."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from .run_b4_individual_grid import play, sha, sources
from .sideboard_preflight import check_selected_pool

IN = ['Blade Historian', 'Ophiomancer', 'Talisman of Conviction']
OUT = ['Mayhem Devil', 'Pitiless Plunderer', 'Yawgmoth, Thran Physician']
VALID = {'win', 'loss', 'draw'}
SEED = 5700000000
N = 700

def variants(deck):
    assert len(deck) == 99
    result = [dict(id='reference', maindeck=deck)]
    for inc in IN:
        for cut in OUT:
            assert deck.count(cut) == 1 and inc not in deck
            d = [inc if c == cut else c for c in deck]
            result.append(dict(id=f'{IN.index(inc)}-{OUT.index(cut)}', incoming=inc,
                               outgoing=cut, maindeck=d))
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=8)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[2]
    check = check_selected_pool()
    if not check['ready']:
        raise SystemExit(str(check))
    cfg = json.loads((root/'projects/zurgo/experiments/b4-36-retest-pool/list.json').read_text())
    vs = variants(cfg['maindeck'])
    manifest = dict(bracket='B4', target_valid_pairs=N, seed=SEED, seats='i % 4',
                    sources=sources(), preflight=check, variants=vs,
                    deck_hashes={v['id']: sha(v['maindeck']) for v in vs},
                    timeout_seconds=15, board_limit=300)
    args.out.mkdir(parents=True, exist_ok=True)
    mf = args.out/'run.json'
    if mf.exists():
        if json.loads(mf.read_text()) != manifest:
            raise SystemExit('Manifest changed; use a new output directory')
    else:
        mf.write_text(json.dumps(manifest, indent=2)+'\n')
    rows = {}
    logpath = args.out/'games.jsonl'
    if logpath.exists():
        for line in logpath.open():
            r = json.loads(line)
            rows[r['variant'], r['seed']] = r
    with ProcessPoolExecutor(max_workers=args.workers) as ex, logpath.open('a') as log:
        for start in range(0, 2100, 25):
            def count(v):
                if v['id'] == 'reference':
                    return 0
                return sum(rows.get(('reference', s), {}).get('outcome') in VALID and
                           rows.get((v['id'], s), {}).get('outcome') in VALID
                           for s in range(SEED, SEED+start))
            if all(count(v) >= N for v in vs[1:]):
                break
            seeds = [(SEED+i, i%4) for i in range(start,start+25)]
            jobs = [(v, [s for s in seeds if (v['id'],s[0]) not in rows])
                    for v in vs if v['id']=='reference' or count(v)<N]
            jobs = [(v,s) for v,s in jobs if s]
            for (v,_), results in zip(jobs, ex.map(play, [v for v,s in jobs], [s for v,s in jobs])):
                for r in results:
                    r['variant'] = v['id']
                    rows[v['id'],r['seed']] = r
                    log.write(json.dumps(r, ensure_ascii=False)+'\n')
                    if r['outcome']=='error':
                        log.flush()
                        raise RuntimeError(r.get('error'))
            log.flush()
            print('through',start+25,'pairs', [count(v)+sum(
                rows.get(('reference',s),{}).get('outcome') in VALID and
                rows.get((v['id'],s),{}).get('outcome') in VALID
                for s in range(SEED+start, SEED+start+25)) for v in vs[1:]],flush=True)
        else:
            raise RuntimeError('Seed budget exhausted before target')
    (args.out/'complete.json').write_text(json.dumps(dict(target=N, status='complete'))+'\n')

if __name__=='__main__':
    main()
