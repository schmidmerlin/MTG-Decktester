"""Paired new seeds: alternatives specifically replacing Arbor Elf."""
from experiment_elands import *

BOREAL='Boreal Druid';LOAM='Llanowar Loamspeaker'
cards[BOREAL]=dict(name=BOREAL,mana_cost='{G}',cmc=1,colors=['G'],color_identity=['G'],type_line='Snow Creature — Elf Druid',oracle_text='{T}: Add {C}.',power='1',toughness='1')
cards[LOAM]=dict(name=LOAM,mana_cost='{1}{G}',cmc=2,colors=['G'],color_identity=['G'],type_line='Creature — Elf Druid',oracle_text='{T}: Add one mana of any color.',power='1',toughness='3')
DORK.update({BOREAL:'C',LOAM:'WURG'})
ACCEL.update((BOREAL,LOAM));cheap.add(BOREAL)

class CompareRamp(LandRamp):
 def priority(g,n):
  if n in (BOREAL,LOAM):return 10 if g.turn<=3 else 5
  return super().priority(n)

builds={
 'F36':[TV if x==ARBOR else x for x in base_e],
 'E36':base_e,
 'B36':swapped(base_e,ARBOR,BOREAL),
 'L36':swapped(base_e,ARBOR,LOAM),
 'U36':swapped(base_e,ARBOR,US),
}
assert all(len(d)==len(set(d))==99 and sum(map(landopt,d))==36 for d in builds.values())
NALT=3500
def game(s):
 rows=[]
 for name,d in builds.items():
  r=CompareRamp(s,name,custom=d).results();r[11]['mode']='arbor_alternatives'
  rows.append(json.dumps(r,ensure_ascii=False))
 return '\n'.join(rows)+'\n'
if __name__=='__main__':
 print('design',NALT,len(builds),flush=True)
 start=time.time()
 with multiprocessing.Pool(8) as mp,gzip.open('../arbor_alternativen.jsonl.gz','xt',compresslevel=2) as f:
  for i,rows in enumerate(mp.imap(game,(seed_for(j,129000000) for j in range(NALT)),chunksize=2),1):
   f.write(rows)
   if i%500==0:print(i,round(time.time()-start,1),flush=True)
 print('done',i)
