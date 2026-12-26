from combo import *
from dataclasses import dataclass,field
# Weight, combo offset, removal capacity in draws, generic combat profile, lines, stax priority
plans={
 'Board':(30,-15,4,0,('Tapper','Commander','Tapper','Faehigkeit'),(H,D)),
 'Ramp':(20,-5,4,2,('Commander','Tapper','Zauber','Commander'),(D,H,V)),
 'Artefakte':(15,10,5,2,('Artefakt','Artefakt','Gratis','Faehigkeit'),(th,V,B,D)),
 'Friedhof':(15,10,5,2,('Reanimation','Reanimation','Friedhof','Commander'),(DEN,P,D,th)),
 'Spells':(10,15,6,3,('Friedhof','Gratis','Zauber','Zauber'),(th,V,B,D)),
 'Control':(10,10,8,1,('Zauber','Artefakt','Commander','Gratis'),(th,V,D,B))}
assert sum(v[0] for v in plans.values())==100 and sum(v[0]*v[1] for v in plans.values())==0
@dataclass
class Rival:
 kind:str
 combo:bool
 enabled:bool
 line:str
 start:int
 draws:list
 stage:str='bereit'
 reason:str=''
 notice:bool=False
 tried:int=0
 notes:list=field(default_factory=list)
 targets:list=field(default_factory=list)
 effects:Counter=field(default_factory=Counter)
 last:int=0
 def stock(self,t):return sum(x<=7+t for x in self.draws)
 def spend(self,t,target):
  self.draws.remove(min(self.draws))
  self.targets.append(target)
def make(s,i,soft,assembly):
 r=random.Random(710000000+4*s+i)
 kind=r.choices(list(plans),[x[0] for x in plans.values()])[0]
 w,delta,qty,profile,lines,prio=plans[kind]
 combo=r.randrange(100)<(25 if soft else 75)+delta
 assembled=r.random()<assembly
 line=r.choice(lines);start=r.choice([8,8,9,10] if soft else [6,6,7,8])
 return Rival(kind,combo,combo and assembled,line,start,r.sample(range(1,100),qty))
class Pod(Tempo):
 def __init__(g,s,deck=main,assembly=None):
  super().__init__(s,deck=deck)
  if assembly is None:assembly=.4 if g.soft else .5
  g.rivals=[make(s,i,g.soft,assembly) for i in range(3)]
  g.control=1;g.winner=-1
 def threat(g,i):
  r=g.rivals[i]
  return sum(u[0] for u in g.units[i])+g.rocks[i]*2+int(r.stage in ('Tapper','Artefakt') or r.notice and r.stage!='fertig')*22+int(r.kind=='Control' and 1 not in g.used)*6
 def keepmother(g):
  return bool(g.live()) and g.has(M)
 def select_control(g):
  alive=g.live()
  if alive:
   g.control=max(alive,key=lambda i:(g.mana[i]>=2+g.has(th),plans[g.rivals[i].kind][2],g.mana[i]))

 def opponent(g,i,e,t):
  kind=g.rivals[i].kind
  g.safe=False
  g.rock_rate=.60 if kind=='Artefakte' else .38 if kind=='Ramp' else .24
  g.grave_rate=.55 if kind=='Friedhof' else .05
  g.spell_rate=.75 if kind in ('Spells','Control') else .40
  old=g.prof;g.prof=plans[g.rivals[i].kind][3]
  try:super().opponent(i,e,t)
  finally:g.prof=old
 def startenemy(g,i,t):
  g.rivals[i].last=t
  super().startenemy(i,t)
  r=g.rivals[i]
  if t<=8 and g.has(H) and g.roll(11)<.65:r.effects[H]+=1
 def background(g,i,t):
  r=g.rivals[i];old=g.ccost[i];hold=r.enabled and r.line=='Commander' and r.stage!='fertig'
  if hold:g.ccost[i]=100
  if not hold and g.has(D) and not g.chiefs[i] and g.mana[i]>=old and t>=3+g.soft:r.effects[D]+=1
  before=g.stats.copy()
  try:super().background(i,t)
  finally:
   if hold:g.ccost[i]=old
   if g.stats['dennick']>before['dennick']:r.effects[DEN]+=1
   if g.stats['priest']>before['priest']:r.effects[P]+=1
   if g.has(th) and any(g.stats[x]>before[x] for x in ['routine','rock']):r.effects[th]+=1
 def finish(g,i,why):
  r=g.rivals[i];r.reason=why;r.stage='fertig';r.notes.append(why)
  if why=='Sieg':g.end='loss_combo';g.winner=i
 def wait(g,i,why):
  r=g.rivals[i];r.notes.append(why)
  if why in (D,H,th,P,DEN,B,V):r.effects[why]+=1
  g.stats['delay']+=1
 def destroyrock(g,n):
  for i in g.live():
   if g.rivals[i].stage=='Artefakt':return g.finish(i,n)
  super().destroyrock(n)
 def wipe(g,destroy):
  super().wipe(destroy)
  for i in g.live():
   if g.rivals[i].stage=='Tapper':g.finish(i,'Wipe')
 def obstacle(g,i):
  r=g.rivals[i];k=r.line
  if k in ('Commander','Friedhof') and g.has(D):return D
  if k=='Reanimation':
   if g.has(DEN):return DEN
   if g.has(P):return P
  if k=='Gratis' and not g.has(th):
   if g.has(V):return V
   if g.has(B):return B
  if k=='Zauber' and g.lands[i]<6 and g.has(V):return V
  if k=='Tapper' and g.has(H):return H
  return None
 def clear(g,i,p):
  r=g.rivals[i];n=p['n'];price=1+int(g.has(th))
  if r.stock(g.round)<=0 or g.shroud(p) or g.mana[i]<price+2*(n==T):return
  g.tax();g.logx['absorbed'][n]+=1;r.spend(g.round,n);g.mana[i]-=price+2*(n==T);g.stats['out']+=1;g.enemycast(i)
  g.protect('spot',p)
  for q in g.permanents(M):
   if (g.ready(q) or g.has(SH)) and not q['tap']:q['tap']=True;g.rescue(M,[p]);g.stats['protectedOut']+=1;return
  reply=g.react([LR,sw,GD,HI,DT,sink,CC,TP])
  if reply==CC:g.phase([p])
  if reply==TP:g.phase(g.board[:]);g.safe=g.veil=True
  if reply==GD:g.phase([p])
  if reply==LR:p['tap']=False
  if reply==sw:g.units[i].append([2,1,g.has(H),g.round])
  if reply:g.rescue(reply,[p]);g.stats['protectedOut']+=1;return
  g.life+=g.effective_power(p);g.board.remove(p)
 def score_target(g,i,p):
  r=g.rivals[i];n=p['n'];prefs=plans[r.kind][-1]
  if g.shroud(p):return -1
  if r.enabled and r.stage=="bereit" and g.round>=r.start-1 and n==g.obstacle(i):return 200
  if n in prefs:
   active={D:not g.chiefs[i],H:True,th:True,P:not g.graves[i],DEN:not g.graves[i],V:r.combo and r.line in ('Gratis','Zauber') and g.obstacle(i)==V,B:r.combo and r.line=='Gratis' and g.obstacle(i)==B}
   if active[n]:return 120-8*prefs.index(n)
  if n in (ky,jet,grem) and len(g.creatures())>=4:return 112
  if n==cmd:return 85 if r.kind in ('Board','Control') else 70
  if n in (EV,kat,her,I,'Bloom Tender'):return 85 if g.round<=5 else 61
  if n in (Q,S,F,'Captain Sisay'):return 80
  return g.effective_power(p)*7
 def check(g,i,e):
  r=g.rivals[i];t=g.round
  g.named_wipe(i,t)
  if e==1 and i==g.control and 1 not in g.used and not g.namedThisTurn:
   # Reuse the wipe logic. Its owner is selected once per round.
   Tempo.check(g,i,1)
  if g.endcheck() or i not in g.live():return
  due=r.enabled and t>=r.start and r.stage!='fertig'
  if r.enabled and t==r.start-1:r.notice=r.line in ('Gratis','Zauber','Friedhof','Reanimation','Artefakt')
  if t>=2+g.soft and r.stock(t)>0 and g.creatures():
   p=max(g.creatures(),key=lambda x:g.score_target(i,x))
   priority=g.score_target(i,p)
   if (not due and (priority>=100 or e==0 and priority>=35)) or (due and r.stage=='bereit' and priority==200):
    g.clear(i,p)
  if due and not g.endcheck() and i in g.live():g.attempt(i)
 def table(g,i,permanent=False):
  r=g.rivals[i]
  if r.line=='Faehigkeit':return False
  for j in ((i+1)%3,(i+2)%3):
   a=g.rivals[j]
   if j not in g.live() or not a.stock(a.last):continue
   counter={'Board':0,'Ramp':10,'Friedhof':10,'Artefakte':25,'Spells':40,'Control':60}[a.kind]
   # Deterministic suitability of the next available answer.
   roll=random.Random(930000000+g.seed*400+j*100+min(a.draws)).randrange(100)
   if permanent:
    if roll<counter or (r.line=='Artefakt' and roll<counter+(100-counter)*.6):continue
   elif roll>=counter:continue
   price=(1 if permanent else 2)+int(g.has(th))
   if g.mana[j]<price:continue
   g.tax();a.spend(a.last,'Tisch-'+r.line);g.mana[j]-=price
   old=g.opp,g.other;g.opp=j;g.other=False
   g.enemycast(j);g.opp,g.other=old
   g.finish(i,'Tischantwort');return True
  return False
 def intervene(g,i):
  if g.table(i,True):return
  r=g.rivals[i]
  if r.stage=='Artefakt':choices=['Resculpt',sink]
  else:choices=removal+[sink]
  reply=g.react(choices)
  if reply in (ER,'Path to Exile'):g.lands[i]=min(8,g.lands[i]+1)
  if reply:g.finish(i,reply)
 def attempt(g,i):
  r=g.rivals[i]
  k=r.line
  if not r.tried:r.tried=g.round
  if r.stage in ('Tapper','Artefakt'):
   g.intervene(i)
   if r.stage=='fertig':return
   if g.mana[i]<1:return g.wait(i,'Aktivierungsmana')
   g.mana[i]-=1;return g.finish(i,'Sieg')
  if k=='Faehigkeit':
   if g.mana[i]<3:return g.wait(i,'Mana')
   g.mana[i]-=3;return g.finish(i,'Sieg')
  non=k not in ('Commander','Tapper')
  # A visible setup telegraphs the next main phase. Silence is pre-cast only.
  if r.notice and non and g.has(E):
   g.board.remove(g.permanents(E)[0]);return g.wait(i,'Ranger vor Cast')
  block=g.obstacle(i)
  if block:
   g.stats['stax']+=1
   if g.hp[i]<=0 or g.endcheck():return
   block=g.obstacle(i)
   if block and block!=H:return g.wait(i,block)
  cost=BASE[k]+int(non and g.has(th))
  if g.mana[i]<cost:return g.wait(i,th if non and g.has(th) and g.mana[i]==cost-1 else 'Mana')
  g.mana[i]-=cost
  if non:g.tax()
  if non:g.enemycast(i)
  if g.hp[i]<=0 or g.endcheck():return
  if g.table(i):return
  if non and k!='Artefakt':choices=[sw,fg,den,'Delay',sink]
  elif non:choices=[fg,den,'Delay',sink]
  else:choices=[den,'Delay',sink]
  reply=g.react(choices)
  if reply:
   if reply==sw:g.units[i].append([2,1,g.has(H),g.round])
   return g.finish(i,reply)
  if k=='Reanimation' and not g.has(P) and g.react([P]):
   # Flash before the reanimation spell resolves.
   g.enter_cre(g.addperm(P));return g.finish(i,'Priest im Flash')
  if k in ('Tapper','Artefakt'):
   # Tapper has haste but requires a second, non-mana setup trigger.
   # An artifact requires a full round before activation.
   r.stage=k
   if k=='Tapper':g.alarm()
   g.intervene(i)
   if r.stage=='fertig' or g.hp[i]<=0:return
   if k=='Artefakt':return g.wait(i,'Aufbau Artefakt')
   if g.has(H):return g.wait(i,H)
   if g.mana[i]<1:return g.wait(i,'Aktivierungsmana')
   g.mana[i]-=1
  return g.finish(i,'Sieg')
