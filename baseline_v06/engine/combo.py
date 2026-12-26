"""Skript für die letzte benötigte Aktion einer gegnerischen Combo."""
from tempo import *
LINES=('Commander','Reanimation','Friedhof','Gratis','Tapper','Artefakt','Zauber','Faehigkeit')
RATES={3.5:(10,20,20,50),4:(20,35,35,70)}
BASE={'Commander':4,'Reanimation':2,'Friedhof':3,'Gratis':0,'Tapper':3,'Artefakt':3,'Zauber':6,'Faehigkeit':3}
class Combo(Tempo):
 def __init__(g,s,deck=main,scale=1,line=None,start=None,out=None):
  super().__init__(s,deck=deck)
  r=random.Random(710000000+s)
  chance=RATES[3.5 if g.soft else 4][g.prof]*scale
  g.enabled=r.randrange(100)<chance if line is None else True
  g.line=line or r.choice(LINES)
  g.start=start or r.choice([8,8,9,10] if g.soft else [6,6,7,8])
  g.out=r.random()<.5 if out is None else out
  g.stage='bereit';g.reason='';g.tried=0;g.notice=False;g.notes=[]
 def finish(g,why):
  g.reason=why;g.stage='fertig';g.used.add(3);g.notes.append(why)
  if why=='Sieg':g.end='loss_combo'
 def wait(g,why):
  g.notes.append(why);g.stats['delay']+=1
 def destroyrock(g,n):
  if g.stage=='Artefakt' and g.hp[2]>0:
   g.finish(n);return
  super().destroyrock(n)
 def wipe(g,destroy):
  super().wipe(destroy)
  if g.stage=='Tapper':g.finish('Wipe')
 def background(g,i,t):
  # Keep the commander in the command zone for this specific script.
  if i==2 and g.enabled and g.line=='Commander' and g.stage!='fertig':
   old=g.ccost[i];g.ccost[i]=100
   try:super().background(i,t)
   finally:g.ccost[i]=old
  else:super().background(i,t)
 def obstacle(g):
  kind=g.line
  if kind in ('Commander','Friedhof') and g.has(D):return D
  if kind=='Reanimation':
   if g.has(DEN):return DEN
   if g.has(P):return P
  if kind=='Gratis' and not g.has(th):
   if g.has(V):return V
   if g.has(B):return B
  if kind=='Zauber' and g.lands[2]<6 and g.has(V):return V
  return None
 def clear(g,n):
  # One scripted exile spell drawn from the common removal budget.
  price=1+int(g.has(th))
  p=g.permanents(n)[0]
  if not g.out or 0 in g.used or g.shroud(p) or g.mana[2]<price:return
  g.out=False;g.used.add(0);g.mana[2]-=price;g.stats['out']+=1
  g.enemycast(2)
  for q in g.permanents(M):
   if g.ready(q) and not q['tap']:
    q['tap']=True;g.stats['protectedOut']+=1;return
  reply=g.react([LR,sw,GD,sink])
  if reply==GD:g.phase([p])
  if reply==LR:p['tap']=False
  if reply==sw:g.units[2].append([2,1,g.has(H),g.round])
  if reply:
   g.stats['protectedOut']+=1;return
  g.life+=g.effective_power(p);g.board.remove(p)
 def intervene(g):
  if g.stage=='Artefakt':choices=['Resculpt','Generous Gift','Chain of Vapor',sink]
  else:choices=removal+[sink]
  reply=g.react(choices)
  if reply:g.finish(reply)
 def attempt(g):
  k=g.line
  if not g.tried:g.tried=g.round
  if g.stage in ('Tapper','Artefakt'):
   g.intervene()
   if g.stage=='fertig':return
   if g.mana[2]<1:return g.wait('Aktivierungsmana')
   g.mana[2]-=1;return g.finish('Sieg')
  if k=='Faehigkeit':
   if g.mana[2]<3:return g.wait('Mana')
   g.mana[2]-=3;return g.finish('Sieg')
  non=k not in ('Commander','Tapper')
  # A visible setup telegraphs the next main phase. Silence is pre-cast only.
  if g.notice and non and g.has(E):
   g.board.remove(g.permanents(E)[0]);return g.wait('Ranger vor Cast')
  block=g.obstacle()
  if block:
   g.stats['stax']+=1;g.clear(block)
   if g.hp[2]<=0 or g.endcheck():return
   block=g.obstacle()
   if block:return g.wait(block)
  cost=BASE[k]+int(non and g.has(th))
  if g.mana[2]<cost:return g.wait('Steuer' if non and g.has(th) and g.mana[2]==cost-1 else 'Mana')
  g.mana[2]-=cost
  if non:g.enemycast(2)
  if g.hp[2]<=0 or g.endcheck():return
  if non and k!='Artefakt':choices=[sw,fg,den,'Delay',sink]
  elif non:choices=[fg,den,'Delay',sink]
  else:choices=[den,'Delay',sink]
  reply=g.react(choices)
  if reply:
   if reply==sw:g.units[2].append([2,1,g.has(H),g.round])
   return g.finish(reply)
  if k=='Reanimation' and g.react([P]):
   # Flash before the reanimation spell resolves.
   g.enter_cre(g.addperm(P));return g.finish('Priest im Flash')
  if k in ('Tapper','Artefakt'):
   # Tapper has haste but requires a second, non-mana setup trigger.
   # An artifact requires a full round before activation.
   g.stage=k
   if k=='Tapper':g.alarm()
   g.intervene()
   if g.stage=='fertig' or g.hp[2]<=0:return
   if k=='Artefakt':return g.wait('Aufbau Artefakt')
   if g.has(H):return g.wait(H)
   if g.mana[2]<1:return g.wait('Aktivierungsmana')
   g.mana[2]-=1
  return g.finish('Sieg')
 def check(g,i,e):
  if e!=3:super().check(i,e)
  if i!=2 or not g.enabled or 3 in g.used or g.endcheck() or g.hp[2]<=0:return
  if g.round==g.start-1:
   g.notice=g.line in ('Gratis','Zauber','Friedhof','Reanimation','Artefakt')
  if g.round>=g.start:g.attempt()
