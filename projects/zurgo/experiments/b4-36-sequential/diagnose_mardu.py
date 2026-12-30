import sys,json,collections
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from projects.zurgo.run_sideboard import game,BoardComplexityLimit
from projects.zurgo.sideboard_rules import SideboardB4
P=Path(__file__).parent
def one(seed):
 c=collections.Counter()
 link=SideboardB4.link_creature; attack=SideboardB4.resolve_attack
 willingness=SideboardB4.attack_willingness
 def linked(self,s):
  options=[x for x in self.units(0) if x is not s and not x.token and x.uid in self.ids and 'shroud' not in x.traits]
  c['etb']+=1
  if options:
   x=max(options,key=lambda x:(not x.commander,self.value(x)))
   c['target: '+self.name(x)]+=1
  else:c['no_target']+=1
  result=link(self,s)
  if s.uid in self.exiled_links:c['linked']+=1
  return result
 def attacking(self,s,n,*a,**kw):
  if n=='Mardu Siegebreaker':
   c['attack_triggers']+=1
   if s.uid in self.exiled_links:c['linked_attack_triggers']+=1
  return attack(self,s,n,*a,**kw)
 def willing(self,i,x):
  if i==0 and self.name(x)=='Mardu Siegebreaker':c['attack_evaluations']+=1
  return willingness(self,i,x)
 SideboardB4.link_creature=linked;SideboardB4.resolve_attack=attacking
 SideboardB4.attack_willingness=willing
 try:
  deck=json.loads((P/'list.json').read_text())['maindeck']
  r=game('B4',seed,seed%4,dict(maindeck=deck),board_limit=300)
  if r['outcome'] not in ('win','loss','draw'):return r['outcome'],{}
  for e in r['events']:
   if e.get('card','').rsplit('#',1)[0]=='Mardu Siegebreaker' and e['event'] in ('access','cast'):
    c[e['event']]+=1
  return r['outcome'],dict(c)
 except BoardComplexityLimit:return 'technical_limit',{}
 finally:
  SideboardB4.link_creature=link;SideboardB4.resolve_attack=attack
  SideboardB4.attack_willingness=willingness
def chunk(ss):return [one(s) for s in ss]
if __name__=='__main__':
 c=collections.Counter();o=collections.Counter();g=collections.defaultdict(collections.Counter)
 with ProcessPoolExecutor(max_workers=8) as ex:
  for batch in ex.map(chunk,[range(5000000000+i,5000000010+i) for i in range(0,500,10)]):
   for outcome,counts in batch:
    o[outcome]+=1;c.update(counts)
    for k,v in counts.items():
     if v:g[k][outcome]+=1
 result=dict(attempts=500,outcomes=dict(o),events=dict(c),games_with_event=dict(g))
 (P/'mardu-diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
