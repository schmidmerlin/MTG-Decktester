"""Summarise paired GC screening without treating conditional card WR as deck lift."""
import argparse
from collections import Counter
import csv
import gzip
import json
import math
from pathlib import Path
from .run_gc_finalists import CANDIDATES, VALID, N, plan

def wilson(w, n):
    if not n:
        return None, None
    z = 1.96
    p = w/n
    c = (p + z*z/(2*n))/(1+z*z/n)
    h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return 100*(c-h), 100*(c+h)

def read(folder, name):
    with gzip.open(folder/'games'/(name.replace(' ', '_')+'.jsonl.gz'), 'rt', encoding='utf8') as f:
        return [json.loads(line) for line in f]

def report(folder):
    ref = read(folder, 'reference')
    summary = []
    cards = []
    deck, _, _, _ = plan()
    candidates = json.loads((folder/'plan.json').read_text())['candidates']
    for name in candidates:
        raw = read(folder, name)
        pairs = [(a,b) for a,b in zip(raw,ref) if a['outcome'] in VALID and b['outcome'] in VALID][:N]
        if len(pairs) != N:
            raise ValueError(f'{name}: only {len(pairs)} valid pairs')
        diff = [int(a['outcome']=='win')-int(b['outcome']=='win') for a,b in pairs]
        d = sum(diff)/N
        se = math.sqrt(sum((x-d)**2 for x in diff)/(N-1)/N)
        wins = sum(a['outcome']=='win' for a,b in pairs)
        rw = sum(b['outcome']=='win' for a,b in pairs)
        summary.append(dict(card=name, n=N, wins=wins, reference_wins=rw,
                            deck_wr=100*wins/N, reference_wr=100*rw/N,
                            delta_pp=100*d, delta_low=100*(d-1.96*se), delta_high=100*(d+1.96*se),
                            attempts=len(raw), outcomes=dict(Counter(a['outcome'] for a in raw))))
        for card in sorted(set(deck) | {name}):
            row = dict(arm=name, card=card)
            for metric in ('drawn','played','t4'):
                obs = [a for a,b in pairs if card in a.get(metric, [])]
                w, n = sum(a['outcome']=='win' for a in obs), len(obs)
                lo, hi = wilson(w,n)
                row.update({metric+'_n':n, metric+'_wins':w,
                            metric+'_wr':100*w/n if n else None,
                            metric+'_low':lo, metric+'_high':hi})
            cards.append(row)
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    with (folder/'cards.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(cards[0]))
        writer.writeheader();writer.writerows(cards)
    return summary

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path)
    print(json.dumps(report(p.parse_args().folder),indent=2,ensure_ascii=False))
