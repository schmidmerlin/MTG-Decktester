"""Correct the protected set to the baseline top 20 plus all lands."""
import csv, gzip, json, random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .run_tutor_review import legacy_plan as plan, init, attempt, VALID, SEED
from .run_b3_presence import is_land
from .tutor_review_rules import BASELINE, TUTORS


def main():
    folder=Path('projects/zurgo/results/2026-12-31-b4-tutor-review')
    if 'cut_correction' in json.loads((folder/'manifest.json').read_text()):
        raise SystemExit('Correction already applied')
    with gzip.open(folder/'games.jsonl.gz','rt') as f: rows=[json.loads(x) for x in f]
    deck, old_protected, eligible, _, data=plan()
    with BASELINE.open() as f:
        ranked=sorted((r for r in csv.DictReader(f) if r['origin']=='Main'
                       and r['card'] in deck and r['drawn_wr']),
                      key=lambda r:(-float(r['drawn_wr']),-int(r['drawn_n']),r['card']))
    protected=[r['card'] for r in ranked[:20]]
    full=[n for n in set(deck) if not is_land(n,data) and n not in protected]
    extra=sorted(set(full)-set(eligible))
    assert len(extra)==4
    common=set.intersection(*(set(r['index'] for r in rows if r['tutor']==t and r['outcome'] in VALID)
                              for t in TUTORS))
    indexes=sorted(random.Random(SEED+1).sample(sorted(common),28))
    newcuts=extra*7; random.Random(SEED+2).shuffle(newcuts)
    jobs=[(t,i,cut) for t in TUTORS for i,cut in zip(indexes,newcuts)]
    with ProcessPoolExecutor(max_workers=6,initializer=init) as pool:
        replacement=list(pool.map(attempt,jobs,chunksize=1))
    failures=[r for r in replacement if r['outcome'] not in VALID]
    lookup={(r['tutor'],r['index']):r for r in replacement if r['outcome'] in VALID}
    rows=[lookup.get((r['tutor'],r['index']),r) for r in rows]
    with gzip.open(folder/'games.jsonl.gz','wt') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
    path=folder/'manifest.json';m=json.loads(path.read_text())
    m['protected_top20']=protected;m['eligible_out']=sorted(full)
    m['cut_correction']=dict(extra=extra,indexes=indexes,cuts=newcuts,additional_attempts=len(replacement),failed_replacements=failures,applied=len(lookup),
       method='Replace 28 shared valid seed positions per tutor; all four previously excluded nonlands now eligible.')
    m['sources']['projects/zurgo/expand_tutor_cuts.py']='See committed script'
    path.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
    path=folder/'complete.json';c=json.loads(path.read_text())
    c.update(additional_correction_attempts=len(replacement),recorded_attempts_all_phases=3697+140+4+len(replacement),correction_failed=len(failures))
    path.write_text(json.dumps(c,indent=2,ensure_ascii=False)+'\n')
    print('Corrected',len(replacement),'games; extra cuts:',extra)


if __name__=='__main__': main()
