"""Extend an unchanged exploratory cohort with disjoint seeds.

Only game count changes. The selection, pilot, opponents and rules must remain
at the same revision as the source run. Record that revision with --revision.
"""
import argparse,json,subprocess,sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_accepted_exploratory as r


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--revision',required=True)
    p.add_argument('--additional',type=int,default=160)
    p.add_argument('--workers',type=int,default=8)
    a=p.parse_args()
    config=json.loads((a.source/'run.json').read_text())
    variants=json.loads((a.source/'selection.json').read_text())
    if config['status']!='finished' or not config['validation']['ready']:
        p.error('source must be a finished validated run')
    if not 1<=a.additional<=260 or not 1<=a.workers<=32:
        p.error('invalid extension size or worker count')
    if config['games_per_variant']+a.additional>300:p.error('300 game limit per variant')
    expected=list(r.base.sample_variants(r.base.engine.original_main,r.names,config['swaps'],len(variants),config['selection_seed']))
    if variants!=expected or config['pool_sha256']!=r.base.digest(r.names):
        p.error('selection or pool differs from source')
    if not r.validate()['ready']:p.error('pool validation failed')
    # Reserve a disjoint index range. Each index maps to a unique engine seed.
    start=40000
    jobs=(('B4',v,start+v['id']*a.additional+j) for v in variants for j in range(a.additional))
    a.out.mkdir(parents=True,exist_ok=False)
    r.base.write_json(a.out/'selection.json',variants)
    counts=Counter()
    with (a.out/'games.jsonl').open('x',encoding='utf8') as f:
        with (a.source/'games.jsonl').open(encoding='utf8') as src:
            for line in src:
                result=json.loads(line)
                if result.get('outcome')=='error':raise ValueError('source has errors')
                f.write(line);counts[result['outcome']]+=1
        with Pool(a.workers) as pool:
            for result in pool.imap(r.base.engine.task,jobs,chunksize=1):
                counts[result['outcome']]+=1
                f.write(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
    config.update(status='failed' if counts['error'] else 'finished',
        games_completed=sum(counts.values()),outcomes=dict(counts),
        games_per_variant=config['games_per_variant']+a.additional,
        extension=dict(source=str(a.source),revision=a.revision,
                       index_start=start,additional_per_variant=a.additional))
    r.base.write_json(a.out/'run.json',config)
    if counts['error']:raise SystemExit('Technical errors recorded; review before reporting.')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report_randomswap.py')),
        str(a.out),str(a.out/'report'),'--pool',str(r.ROOT/'projects/aragorn/accepted_exploratory_pool.json')],
        check=True,cwd=r.ROOT)

if __name__=='__main__':main()
