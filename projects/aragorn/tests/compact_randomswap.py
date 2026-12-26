"""Losslessly preserve the report-relevant game data in a compressed archive."""
import argparse,gzip,json
from pathlib import Path

def compact(r):
    if r['outcome'] not in ('win','loss','draw'):return r
    cards=[]
    for n,rec in r['records'].items():
        a=r['access'].get(n);played=rec.get('played')
        if a is not None or played is not None:
            cards.append([n, a, played])
    return {k:v for k,v in r.items() if k not in ('records','access')}|{'cards':cards}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('run',type=Path);p.add_argument('archive',type=Path)
    a=p.parse_args()
    with gzip.open(a.archive,'xt',encoding='utf8',compresslevel=9) as out:
        for line in (a.run/'games.jsonl').open():
            out.write(json.dumps(compact(json.loads(line)),ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main()
