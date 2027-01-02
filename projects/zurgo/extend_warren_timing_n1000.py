"""Extend the published paired Warren timing experiment to N1000."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
from . import run_warren_timing_comparison as previous
from . import run_current_main_n500 as base
from .warren_analysis import interval

N = 1000
PRIOR = Path(__file__).parent/'results/2027-01-02-b4-warren-timing-n300'
BASELINE = previous.BASELINE


def read(path):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        return list(map(json.loads, f))


def write(path, rows):
    with gzip.open(path, 'wt', encoding='utf8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False)+'\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    baseline_all = read(BASELINE)
    valid_base = [g for g in baseline_all if g['outcome'] in base.VALID]
    prior_policy = read(PRIOR/'policy_games.jsonl.gz')
    prior_manifest = json.loads((PRIOR/'manifest.json').read_text())
    cfg = json.loads(base.BASE.read_text())
    assert cfg['deck_sha256'] == prior_manifest['deck_sha256']
    assert base.sha(cfg['maindeck']) == cfg['deck_sha256']
    assert len(prior_policy) == 300
    assert [g['index'] for g in valid_base[:300]] == [g['index'] for g in prior_policy]
    assert all(g['outcome'] in base.VALID for g in prior_policy)
    current = base.sources()
    changed = [p for p,h in prior_manifest['sources'].items() if current.get(p) != h]
    assert not changed, f'Incompatible source changes: {changed}'
    indices = [g['index'] for g in valid_base[300:N]]
    assert len(indices) == 700
    if not args.execute:
        print('Plan: reuse 300 pairs and 700 baseline games; run 700 policy games.')
        return
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = dict(bracket='B4', target_pairs=N, reused_pairs=300, new_policy_games=700,
        reused_baseline_games=N, deck_sha256=cfg['deck_sha256'],
        prior=str(PRIOR.relative_to(base.ROOT)), prior_policy_sha256=digest(PRIOR/'policy_games.jsonl.gz'),
        baseline=str(BASELINE.relative_to(base.ROOT)), baseline_sha256=digest(BASELINE),
        indices=[g['index'] for g in valid_base[:N]], sources=current,
        policy='Unchanged from N300: only play if sole legal main play or three small nonattacking tokens fund a real three-Treasure refund.',
        limits='15 seconds, 30 rounds, 300 permanents; replace invalid pairs using fresh matched seeds up to index 1099.')
    (args.out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    base.init()
    lookup = {g['index']:g for g in valid_base}
    policy = list(prior_policy)
    with ProcessPoolExecutor(max_workers=args.workers, initializer=base.init) as pool:
        policy.extend(pool.map(previous.attempt, indices, chunksize=1))
        paired = [(lookup[g['index']],g) for g in policy if g['outcome'] in base.VALID]
        if any(g['outcome']=='error' for g in policy):
            write(args.out/'policy_games.jsonl.gz', policy)
            raise RuntimeError('Policy errors; inspect stored games')
        index = max(g['index'] for g in baseline_all)+1
        supplemental = []
        while len(paired)<N:
            size = min(N-len(paired), 24, 1100-index)
            if size <= 0:
                break
            for i,b in zip(range(index,index+size), pool.map(previous.attempt,range(index,index+size),chunksize=1)):
                if b['outcome']=='error':
                    raise RuntimeError(b['reason'])
                policy.append(b)
                a=base.attempt(i)
                if a['outcome']=='error':
                    raise RuntimeError(a['reason'])
                supplemental.append(a)
                if a['outcome'] in base.VALID and b['outcome'] in base.VALID:
                    paired.append((a,b))
            index += size
    write(args.out/'policy_games.jsonl.gz', policy)
    write(args.out/'baseline_games.jsonl.gz', ({k:v for k,v in a.items() if k!='trace'} for a,b in paired))
    if supplemental:
        write(args.out/'supplemental_baseline.jsonl.gz', supplemental)
    # Keep only complete pairs in the comparison, retaining all attempts above.
    write(args.out/'paired_policy.jsonl.gz', (b for a,b in paired))
    n=len(paired)
    wa=sum(a['outcome']=='win' for a,b in paired)
    wb=sum(b['outcome']=='win' for a,b in paired)
    events=Counter()
    transitions=Counter()
    for a,b in paired:
        events.update(b.get('policy',{}))
        transitions[('win' if a['outcome']=='win' else 'nonwin')+' -> '+
                    ('win' if b['outcome']=='win' else 'nonwin')]+=1
    summary=dict(paired_games=n, target_pairs=N, reused_pairs=300,
        new_policy_attempts=len(policy)-300, supplemental_baseline_attempts=len(supplemental),
        reused_baseline_games=n-len([1 for a,b in paired if a['index']>max(g['index'] for g in baseline_all)]),
        policy_outcomes=dict(Counter(g['outcome'] for g in policy)),
        baseline=dict(wins=wa,wr=round(100*wa/n,2),wilson_95=interval(wa,n)),
        policy=dict(wins=wb,wr=round(100*wb/n,2),wilson_95=interval(wb,n)),
        difference_pp=round(100*(wb-wa)/n,2),
        paired_bootstrap_95_pp=previous.bootstrap_difference(paired),
        transitions=dict(transitions), policy_events=dict(events),
        outcomes=dict(Counter(b['outcome'] for a,b in paired)),
        technical_limits=sum(g['outcome']=='technical_limit' for g in policy))
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    if n != N:
        raise RuntimeError(f'Only {n} complete pairs within budget')


if __name__=='__main__':
    main()
