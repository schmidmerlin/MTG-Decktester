from bridge import Adapter,Match,Hero,PROFILES,MAIN_DECK,cmd
from b4 import High,PLANS
import itertools,sys,json,traceback,random
from collections import Counter
class Four(Adapter,High):
 def __init__(self,seed,pod,hero_class=None):
  super().__init__(seed,pod,hero_class=hero_class);self.setup()
 def attempt(self,i):
  q=self.plans[i];p=self.players[i];g=self.g
  if not q['enabled'] or q['done'] or p.turns<q['start']:return
  line=q['line']
  if 'piece' not in q and self.players[0].alive:
   for x in self.pieces(0):
    if line in getattr(x,'blocks',()) and not (line=='free' and g.has('Thalia, Guardian of Thraben')):
     self.note('combo_delayed',player=i,reason=x.ref['n'],line=line);return
   if line in ('spell','grave','reanimate','free','artifact') and g.has('Thalia, Guardian of Thraben'):
    base=dict(spell=6,grave=3,reanimate=2,free=0,artifact=3)[line]
    if p.mana<base+1:
     self.note('combo_delayed',player=i,reason='Thalia, Guardian of Thraben',line=line);return
    self.spend(i,1,'tax')
  self.line=line;self.caster=i
  super().attempt(i)
 def answer(self,i,kind,why):
  if i or why!='combo':return super().answer(i,kind,why)
  if not self.players[0].alive:return False
  line=self.line
  if kind=='remove':
   opts=['Sink into Stupor'] if line=='artifact' else ['Swords to Plowshares','Path to Exile','Erode','Sink into Stupor']
  else:
   opts=['Arcane Denial','Sink into Stupor']
   if line not in ('commander','tap'):opts.insert(0,'Fierce Guardianship')
   if line in ('reanimate','spell','grave','free'):opts.insert(0,'Swan Song')
  n=self.g.react(opts)
  if n:
   if n=='Swan Song':self.add(self.caster,'unit',2,2,('flying',),token=True)
   self.note('combo_answer',card=n,line=line)
  return bool(n)
 def spend(self,i,cost,why):
  if why=='combo' and self.plans[i]['line'] in ('tap','commander','ability'):
   from core import Table
   return Table.spend(self,i,cost,why)
  return super().spend(i,cost,why)

B3=list(itertools.combinations(PROFILES,3))
B4=[('board','ramp','artifacts'),('board','graveyard','spells'),('ramp','graveyard','control'),('artifacts','spells','control')]
def one(br,k,j,base):
 pod=list(itertools.permutations((B3 if br==3 else B4)[k]))[(j//4)%6]
 seed=base+k*1600+8*(j//4)+j%4
 t=(Four if br==4 else Match)(seed,pod)
 t.roundtrip();g=t.g
 if t.winner==0:assert {e['player'] for e in t.log if e['event']=='eliminated'}=={1,2,3}
 assert not any(e.get('left',0)<0 for e in t.log)
 assert cmd not in g.initial
 assert Counter(e['card'] for e in t.log if e['event']=='castcard')==Counter(n for _,n in g.cast_log)
 return dict(seed=seed,pod=pod,seat=g.seat,table=k,br=br,round=t.round,outcome={None:'limit',0:'win',-1:'draw'}.get(t.winner,'loss'),winner=t.winner,route=t.reason,events=t.log,mulls=g.mulls,protection=g.windows,mana=g.diag.get('manaUsed',{}),effects=g.logx)
if __name__=='__main__':
 b,n,start=map(int,sys.argv[1:])
 for k in range(4):
  for j in range(n):
   try:r=one(b,k,j,start)
   except Exception:
    traceback.print_exc();r=dict(br=b,table=k,j=j,outcome='error')
   print(json.dumps(r))
