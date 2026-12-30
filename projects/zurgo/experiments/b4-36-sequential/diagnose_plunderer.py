import sys,json,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from projects.zurgo.run_sideboard import game,BoardComplexityLimit
from projects.zurgo.sideboard_rules import SideboardB4
P=Path(__file__).parent
def one(seed):
 c=collections.Counter()
 rm=SideboardB4.remove_many
 push=SideboardB4.push
 def remove(self,events):
  events=list(events)
  for x,mode,cause,actor in events:
   if self.owner(x)==0 and x.kind=='unit' and mode in ('destroy','sacrifice','die','legend'):
    c['own_death_attempts']+=1
    if x.token:c['token_death_attempts']+=1
    if x.token and getattr(x,'delayed',False):
     c['mobilize_death_attempts']+=1
     if self.permanents_named('Pitiless Plunderer'):
      c['mobilize_with_plunderer']+=1
  return rm(self,events)
 def queue(self,name,fn,*a,**kw):
  if name=='Pitiless Plunderer':
   c['plunderer_queued']+=1
   def wrapped():
    c['plunderer_resolved']+=1
    return fn()
   return push(self,name,wrapped,*a,**kw)
  return push(self,name,fn,*a,**kw)
 SideboardB4.remove_many=remove;SideboardB4.push=queue
 try:
  deck=json.loads((P/'list.json').read_text())['maindeck']
  r=game('B4',seed,seed%4,dict(maindeck=deck),board_limit=300)
  return r['outcome'],dict(c)
 except BoardComplexityLimit:
  return 'technical_limit',{}
 finally:SideboardB4.remove_many=rm;SideboardB4.push=push
def chunk(seeds):return [one(s) for s in seeds]
if __name__=='__main__':
 c=collections.Counter();o=collections.Counter();groups={}
 with ProcessPoolExecutor(max_workers=8) as ex:
  for rows in ex.map(chunk,[list(range(4900000000+i,4900000000+i+10)) for i in range(0,500,10)]):
   for outcome,counts in rows:
    o[outcome]+=1
    if outcome not in ('win','loss','draw'):continue
    c.update(counts)
    for k,v in counts.items():
     if v:groups.setdefault(k,collections.Counter())[outcome]+=1
 out=dict(attempts=500,outcomes=dict(o),events=dict(c),games_with_event={k:dict(v) for k,v in groups.items()},
  note='Death attempts counted before removal; queued/resolved are actual engine triggers. Delayed tokens include other delayed-sacrifice tokens.')
 (P/'plunderer-diagnostic.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out,indent=2))
