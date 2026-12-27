"""Repeated matched-size fixed subsamples, restricted to testboard candidates."""
import argparse,csv,json,random,statistics
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from compare_rotating_exploratory import ranks,correlate,METRICS

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--adaptive',type=Path,required=True);p.add_argument('--fixed',type=Path,required=True)
    p.add_argument('--repeats',type=int,default=30);a=p.parse_args()
    cfg=json.loads((a.adaptive/'run.json').read_text())
    fc=json.loads((a.fixed/'run.json').read_text())
    with (a.adaptive/'comparison/cards_comparison.csv').open() as f:
        rows=[x for x in csv.DictReader(f) if x['origin']=='Testboard']
    names={x['card'] for x in rows}
    def scores(counts):
        out={}
        for m in METRICS:
            out[m]={n:Fraction(counts[n,m][1],counts[n,m][0]) for n in names if counts[n,m][0]>=20}
        rr=[ranks(out[m]) for m in METRICS]
        out['rank_sum']={n:sum(x[n] for x in rr) for n in names if all(n in x for x in rr)}
        return out
    ac=defaultdict(lambda:[0,0])
    for x in rows:
        for m in METRICS:
            n=int(x['adaptive_'+m+'_n']);v=x['adaptive_'+m+'_wr']
            ac[x['card'],m]=[n,round(float(v)*n/100) if v else 0]
    asc=scores(ac)
    variants={v['id']:v['added'] for v in json.loads((a.fixed/'selection.json').read_text())}
    games=defaultdict(list);total=defaultdict(lambda:[0,0])
    with (a.fixed/'games.jsonl').open() as f:
        for line in f:
            g=json.loads(line);events=[]
            if g['outcome'] in ('win','loss','draw'):
                win=int(g['outcome']=='win')
                for n in variants[g['variant']]:
                    acc=g['access'].get(n)
                    natural=acc and acc['origin'] in ('opening','normal','extra')
                    for m,yes in [('drawn',natural),('played',g['records'][n]['played'] is not None),
                                  ('t4',natural and acc['turn']<=4)]:
                        if yes:
                            events.append((n,m))
                            total[n,m][0]+=1;total[n,m][1]+=win
            games[g['variant']].append((int(g['outcome']=='win'),events))
    rng=random.Random(20261230);series=defaultdict(list)
    base,extra=divmod(cfg['games_completed'],len(games))
    for rep in range(a.repeats):
        sample=defaultdict(lambda:[0,0])
        for i,v in enumerate(sorted(games)):
            for j in rng.sample(range(len(games[v])),min(len(games[v]),base+(i<extra))):
                win,events=games[v][j]
                for key in events:sample[key][0]+=1;sample[key][1]+=win
        remaining=defaultdict(lambda:[0,0])
        for key,(n,w) in total.items():remaining[key]=[n-sample[key][0],w-sample[key][1]]
        sc=scores(sample);hc=scores(remaining)
        for m in (*METRICS,'rank_sum'):
            common=set(asc[m])&set(sc[m])&set(hc[m])
            subset=lambda d:{n:d[n] for n in common}
            x=correlate(subset(asc[m]),subset(hc[m]))
            y=correlate(subset(sc[m]),subset(hc[m]))
            series[m].append((x,y,x-y))
    def describe(v):
        v=sorted(v)
        return dict(median=statistics.median(v),p10=v[int(.1*(len(v)-1))],p90=v[int(.9*(len(v)-1))])
    result=dict(repeats=a.repeats,scope='Testboard only; ranks recomputed within testboard',
      note='Repeated fixed subsamples overlap. Adaptive data is unchanged across repetitions.',
      metrics={m:{label:describe([x[i] for x in v]) for i,label in enumerate(
        ['adaptive_vs_holdout','fixed_matched_vs_holdout','difference'])} for m,v in series.items()})
    (a.adaptive/'comparison/robustness.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
