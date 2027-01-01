"""Compare fixed V3/V4 B4 runs with matched seeds, without new games."""
import csv
import gzip
import json
import math
from .audit import HERE


def compare():
    a=HERE/'results/confirmed-v3-b4-n1000'
    b=HERE/'results/confirmed-v4-b4-n1000'
    def games(p):
        with gzip.open(p/'games.jsonl.gz','rt') as f:
            return {r['seed']:r for r in map(json.loads,f)}
    old,new=games(a),games(b)
    assert old.keys()==new.keys()
    valid={'win','loss','draw'}
    diffs=[int(new[k]['outcome']=='win')-int(old[k]['outcome']=='win')
           for k in old if old[k]['outcome'] in valid and new[k]['outcome'] in valid]
    n=len(diffs)
    mean=sum(diffs)/n
    se=math.sqrt(sum((d-mean)**2 for d in diffs)/(n-1)/n)
    result=dict(paired_valid=n,delta_pp=100*mean,ci95_pp=[100*(mean-1.96*se),100*(mean+1.96*se)],
                gained=diffs.count(1),lost=diffs.count(-1))
    (b/'paired-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    def cards(p):
        with (p/'cards.csv').open() as f:
            return {r['card']:r for r in csv.DictReader(f)}
    x,y=cards(a),cards(b)
    metrics=[k+'_'+v for k in ('drawn','played','t4') for v in ('n','wr')]
    with (b/'v3-v4-cards.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['card','status']+['v'+v+'_'+k for v in ('3','4') for k in metrics])
        for c in sorted(x.keys()|y.keys()):
            w.writerow([c,'retained' if c in x and c in y else 'in' if c in y else 'out']+
                [d.get(c,{}).get(k,'') for d in (x,y) for k in metrics])
    return result


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
