"""Experimental list and B4 baseline review; submitted deck remains unchanged."""
import sys,json,csv,collections,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from projects.zurgo.run_b4_land_and_grid import base,replace
from projects.zurgo.run_b4_combinations import SWAPS
from projects.zurgo.run_b4_individual_grid import play,sha
from projects.zurgo.sideboard_preflight import load_pool,check_selected_pool
from projects.zurgo.review_adapter import submitted
from projects.zurgo.run_b3_presence import is_land
OUT=Path(__file__).parent
ACCEPTED=[('Dark Ritual','Reconnaissance'),('Blood Artist','Arcane Signet'),
 ('Carrion Feeder','Goblin Bombardment'),('Battle Angels of Tyr','Boros Charm'),
 ('Flare of Fortitude','Clever Concealment')]
def main():
 data,deck=base()
 for inc,cut in ACCEPTED:deck=replace(deck,cut,inc)
 zones,board,lands,extra=load_pool()
 cuts=[cut for inc,cut in SWAPS+ACCEPTED]
 incs=[inc for inc,cut in SWAPS+ACCEPTED]
 pool=list(dict.fromkeys([n for n in board if n not in deck]+cuts))
 assert len(deck)==99 and not set(deck)&set(pool)
 assert all(n in data for n in deck+pool)
 assert check_selected_pool()['ready']
 config=dict(bracket='B4',lands=sum(is_land(n,data) for n in deck),
  commander=zones['Commander'],maindeck=deck,testpool=pool,
  land_candidates=lands,accepted_swaps=SWAPS+ACCEPTED,deck_sha256=sha(deck))
 (OUT/'list.json').write_text(json.dumps(config,indent=2,ensure_ascii=False)+'\n')
 names=list(dict.fromkeys(deck+zones['Commander']))
 stats={n:collections.Counter() for n in names}; outcomes=collections.Counter()
 seeds=[(4800000000+i,i%4) for i in range(540)]
 jobs=[seeds[i:i+20] for i in range(0,len(seeds),20)]
 valid=wins=0
 with ProcessPoolExecutor(max_workers=8) as ex:
  for rows in ex.map(play,[dict(maindeck=deck)]*len(jobs),jobs):
   for r in rows:
    o=r['outcome'];outcomes[o]+=1
    if o not in ('win','loss','draw'):continue
    if valid>=500:continue
    valid+=1;wins+=o=='win'
    for k in ('drawn','played','t4'):
     for n in set(r[k]) & stats.keys():
      stats[n][k+'_n']+=1;stats[n][k+'_wins']+=o=='win'
 assert valid==500, (valid,outcomes)
 with (OUT/'cards.csv').open('w',newline='') as f:
  fields=['card','category','drawn_n','drawn_wr','played_n','played_wr','t4_n','t4_wr']
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for n,s in stats.items():
   row=dict(card=n,category='Commander' if n in zones['Commander'] else 'Land' if is_land(n,data) else 'Nonland')
   for k in ('drawn','played','t4'):
    N=s[k+'_n'];row[k+'_n']=N;row[k+'_wr']=100*s[k+'_wins']/N if N else ''
   w.writerow(row)
 (OUT/'summary.json').write_text(json.dumps(dict(valid=valid,wins=wins,wr=100*wins/valid,
  outcomes=dict(outcomes),seed_start=4800000000,attempts=540,used='first 500 valid',
  note='Conditional card metrics are descriptive; not causal. Testpool membership is not new game-path validation.'),indent=2)+'\n')
if __name__=='__main__':main()
