"""All subsets of the five selected Zurgo B4 swaps."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from .run_b4_individual_grid import ROOT, play, sha, sources, write
from .review_adapter import submitted
from .sideboard_preflight import check_selected_pool

SWAPS=[
 ('Venerated Stormsinger','Rising of the Day'),
 ('Gravecrawler',"Martyr's Cause"),
 ('Marionette Apprentice',"Ashnod's Altar"),
 ('Karlach, Fury of Avernus','Talisman of Conviction'),
 ('Ragavan, Nimble Pilferer','Grand Crescendo')]
SEED=4500000000
N=500

def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
 p.add_argument('--workers',type=int,default=8);a=p.parse_args()
 pre=check_selected_pool()
 if not pre['ready']:raise ValueError(pre)
 data,z=submitted()
 gc={x['name']:x for x in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
 main=z['Maindeck'];variants=[]
 for mask in range(32):
  chosen=[s for i,s in enumerate(SWAPS) if mask & (1<<i)]
  mapping={out:inc for inc,out in chosen}
  assert all(main.count(n)==1 for n in mapping)
  deck=[mapping.get(n,n) for n in main]
  assert len(deck)==99 and all(deck.count(inc)==1 for inc,_ in chosen)
  assert sum(n in gc for n in deck+z['Commander'])<=6
  assert sum(n in gc and gc[n]['permanent_fast_mana'] for n in deck)<=3
  variants.append(dict(id=mask,swaps=chosen,maindeck=deck,sha256=sha(deck)))
 a.out.mkdir(parents=True,exist_ok=False)
 write(a.out/'run.json',dict(bracket='B4',attempts_per_configuration=N,seed=SEED,
     swaps=SWAPS,sources=sources(),preflight=pre,board_limit=300,timeout=15,
     method='All 32 subsets including unchanged reference; common seeds and seats'))
 write(a.out/'variants.json',variants)
 seeds=[(SEED+i,i%4) for i in range(N)]
 tasks=[(v,seeds[j:j+10]) for v in variants for j in range(0,N,10)]
 with ProcessPoolExecutor(max_workers=a.workers) as ex,(a.out/'games.jsonl').open('x') as log:
  for i,((v,_),rows) in enumerate(zip(tasks,ex.map(play,[t[0] for t in tasks],[t[1] for t in tasks])),1):
   for row in rows:
    log.write(json.dumps(dict(variant=v['id'],**row))+'\n')
    if row['outcome']=='error':
     log.flush();raise RuntimeError(row['error'])
   if i%50==0:log.flush();print(i//50,'/ 32 configurations',flush=True)
 write(a.out/'complete.json',dict(configurations=32,attempts=32*N))

if __name__=='__main__':main()
