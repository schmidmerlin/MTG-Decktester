"""Complete the explicitly requested 1,000 valid games after technical limits."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from projects.zurgo import run_facebreaker_n1000 as run
from projects.zurgo import run_gc_explore as gc


def main():
    folder=Path(sys.argv[1])
    path=folder/'games.jsonl.gz'
    with gzip.open(path,'rt') as f:
        rows=[json.loads(l) for l in f]
    assert len(rows)==1000 and not (folder/'extension.json').exists()
    valid={'win','loss','draw'}
    count=sum(r['outcome'] in valid for r in rows)
    assert count<1000 and all(r['outcome']!='error' for r in rows)
    deck=json.loads(run.BASE.read_text())['maindeck']
    gc.init()
    extra=[]
    for i in range(1000,1020):
        if count>=1000:break
        row=run.play(deck,i)
        extra.append(row)
        count+=row['outcome'] in valid
        if row['outcome']=='error':break
    with gzip.open(path,'at') as f:
        for row in extra:f.write(json.dumps(row)+'\n')
    outcomes=Counter(r['outcome'] for r in rows+extra)
    (folder/'extension.json').write_text(json.dumps(dict(first_index=1000,
        additional_attempts=len(extra),target_valid=1000,valid=count,max_additional=20),indent=2)+'\n')
    (folder/'complete.json').write_text(json.dumps(dict(attempts=len(rows)+len(extra),
        outcomes=dict(outcomes),target_valid=1000,valid=count),indent=2)+'\n')
    print(dict(outcomes))
    if count<1000:raise SystemExit('Valid target not reached within budget')


if __name__=='__main__':main()
