from test import *
Q='The Queen of Dale';S='Esper Sentinel';M='Mother of Runes';I='Inga and Esika';H='Thalia, Heretic Cathar';P='Containment Priest';F='Professional Face-Breaker';L='Loran of the Third Path';T='Roaming Throne';E='Ranger-Captain of Eos'
KD='Kindred Discovery';B='Boromir, Warden of the Tower';V='Lavinia, Azorius Renegade';D='Drannith Magistrate';A='Aura Shards';DEN='Dennick, Pious Apprentice';HA='Hajar, Loyal Bodyguard';FL='Flawless Maneuver';CC='Clever Concealment';BC='Boros Charm';GD="Galadriel's Dismissal";LR="Legolas's Quick Reflexes"
class Game2(Pilot):
 def __init__(g,s,f,p):
  g.stats=collections.Counter();g.drops=set();g.landed=set();g.rocks=[0]*3;g.chiefs=[False]*3;g.ccost=[3]*3;g.graves=[False]*3;g.muted=False;g.numattack=0;g.phased=[];g.opp=-1;g.other=False;g.last='';g.minlib=99;g.charges=[];g.face=set()
  super().__init__(getattr(g,'testdeck',main),0,s,f,p,s%4)
 def roll(g,n):return random.Random(g.seed*100000+g.round*1000+(g.opp+1)*100+n).random()
 def buffer(g):
  return 5+max(0,7-g.turn)*(2+int(g.has(Q))*3+int(g.has(S))*2)+4*(g.has(Q)+g.has(S))+3*int(g.has(T))
 def draw(g,k=1,source=None):
  if k>len(g.lib) and not g.libraryloss:g.last=source or 'turn/monarch'
  super().draw(k,source);g.minlib=min(g.minlib,len(g.lib))
 def playland(g,n):
  if n not in FETCH:g.landed.add(n)
  super().playland(n)
 def priority(g,n):
  if n in ['Mass Appeal',KD] and len(g.lib)<=g.buffer()+2*len(g.humans())+8:return -20
  if n in [Q,S,I,T,"Forth Eorlingas!",'Horn of Gondor',"Éowyn, Shieldmaiden"] and len(g.lib)<=g.buffer()+18:return -20
  if n in ["Green Sun's Zenith",'Finale of Devastation'] and g.has(P):return -10
  if n==P and g.turn<4:return -5
  if n==A:return 8 if any(g.rocks) else 3
  if n in [L,'Witch Enchanter'] and any(g.rocks):return 8
  if n==D and g.turn in (2,3):return 9
  if n==S and g.turn<=2:return 9
  if n==BC and 1 not in g.used and len(g.creatures())>=3 and g.turn>=4 and sum(g.hp[i] for i in g.live())>16:return -1
  return super().priority(n)
 def cost_for(g,n,x=0):
  if n==FL and g.has(cmd):return int(g.has(th)),[],[]
  return super().cost_for(n,x)
 def payment(g,n,x=0):
  g.prefer=g.has(I) and iscre(n) and mv(n)>=3 and len(g.lib)>g.buffer()+10 and len(g.hand)<5
  try:return super().payment(n,x)
  finally:g.prefer=False
 def keepmother(g):return 0 not in g.used and g.hp[0]>0 and g.has(M)
 def sources(g,n):
  a=super().sources(n)
  return [r for r in a if r[0]['n']!=M] if g.keepmother() else a
 def combat(g):
  save=None
  if g.keepmother():
   save=g.permanents(M)[0];old=save['tap'];save['tap']=True
  super().combat()
  if save:save['tap']=old
 def effective_power(g,p):
  return super().effective_power(p)+int(not p['token'] and g.has('Rising of the Day') and 'Legendary' in typ(p['n']))
 def destroyrock(g,n):
  if n in [A,L] and g.has(KD) and len(g.lib)<=g.buffer()+len(g.humans())+12:
   g.board.remove(g.permanents(KD)[0]);g.stats['removeKD']+=1;return
  for j in reversed(g.live()):
   if g.rocks[j]:g.rocks[j]=0;g.stats['destroy '+n]+=1;return
 def enter_cre(g,p):
  super().enter_cre(p)
  if p['n'] in [L,'Witch Enchanter']:
   for _ in range(1+int(g.has(T) and p['human'])+int(g.has('Annie Joins Up') and p['n']==L)):g.destroyrock(p['n'])
  if g.has(A):g.destroyrock(A)
 def resolve(g,n):
  prior=g.has(n);super().resolve(n)
  if n=='Annie Joins Up' and g.has(n) and not prior:
   targets=[(i,u) for i in g.live() for u in g.units[i] if u[0]<=5]
   if targets:
    j,u=max(targets,key=lambda q:q[1][0]);g.units[j].remove(u)
 def hero(g,t,e):
  g.opp=-1;g.round=t;g.board.extend(g.phased);g.phased=[];g.muted=False;g.numattack=0
  if (t>4 or not getattr(g,"guard4",False)) and g.has(E) and len(g.creatures())>=6 and 2 not in g.used and g.hp[getattr(g,"control",1)]>0 and any(n in g.hand for n in [ak,'Finale of Devastation',BC]):
   g.board.remove(g.permanents(E)[0]);g.muted=True;g.stats['silence']+=1
  super().hero(t,e)
  for n in g.face:
   if n in g.hand:g.hand.remove(n)
  g.face.clear()
 def extra_actions(g):
  if len(g.lib)<=g.buffer()+6:return False
  if g.has('Dol Amroth') and g.has('Captain Sisay') and len(g.hand)<4:
   p=g.permanents('Dol Amroth')[0];q=g.permanents('Captain Sisay')[0]
   if not p['tap'] and p['id'] not in g.lock and q['tap'] and g.ready(q) and not g.shroud(q):
    p['tap']=True
    plan=g.payment(sw)
    if plan and not g.has(th):
     g.pay(plan);q['tap']=False;g.stats['dol']+=1;return True
    p['tap']=False
  if g.combat_done and len(g.hand)<=2 and g.treasure>0 and g.has(F) and len(g.lib)>g.buffer()+12:
   g.treasure-=1;n=g.lib.pop();g.stats['impulse']+=1
   if landopt(n) and not g.used_land:
    g.drops.add(n);g.playland(n);g.used_land=True
   elif not land(n):g.hand.append(n);g.face.add(n)
   return True
  if g.combat_done and g.numattack>=2 and g.has('Minas Tirith') and len(g.hand)<4:
   p=g.permanents('Minas Tirith')[0]
   if not p['tap'] and p['id'] not in g.lock:
    p['tap']=True
    plan=g.payment('Mother of Runes')
    if plan:
     src,u,rem,spent=plan
     if rem or any(i not in u for i in range(len(src))):
      if rem:rem.pop()
      else:
       i=next(i for i in range(len(src)) if i not in u);u[i]=src[i][1][0];rem.extend(u[i][1:])
      g.pay(plan);g.draw(source='Minas Tirith');g.stats['minas']+=1;return True
    p['tap']=False
  return super().extra_actions()
 def startenemy(g,i,t):
  g.opp=i;g.round=t;g.other=False;g.chiefs[i]=any(len(u)>4 for u in g.units[i]);g.lands[i]=min(8,g.lands[i]+1);g.mana[i]=g.lands[i]+g.rocks[i]
  if t<=8 and g.has(H) and g.roll(11)<.65:g.mana[i]-=1;g.stats['nonbasic']+=1
 def enemycast(g,i):
  if i in g.seencast:return
  g.seencast.add(i);g.taxroutine(i)
  g.other=True;g.stats['noncreature']+=1
  if g.has(S):
   for j in range(1+int(g.has(T))):
    x=g.effective_power(g.permanents(S)[0])
    if g.mana[i]>=x and g.roll(20+j)<.7:g.mana[i]-=x;g.stats['paid']+=1
    else:g.draw(source=S)
  if g.has(Q):
   for _ in range(1+int(g.has(T))+int(g.has('Annie Joins Up'))):
    g.draw(source=Q)
    if g.hand:
     n=min(g.hand,key=lambda n:g.bottom_score(n)-(8 if land(n) and (len(g.lib)<g.buffer()+10 or sum(p['land'] for p in g.board)>=4 or sum(land(x) for x in g.hand)>=2) else 0))
     g.hand.remove(n);g.logx['discard'][Q]+=1
     if not land(n):g.token();g.stats['recruit']+=1
 def background(g,i,t):
  if g.mana[i]>=g.ccost[i] and not g.chiefs[i] and t>=3+g.soft:
   if g.has(D):g.stats['drannith']+=1
   else:
    g.mana[i]-=g.ccost[i];g.ccost[i]+=2;g.chiefs[i]=True;g.units[i].append([3,0,g.has(H),t,'chief']);g.alarm();g.stats['chief']+=1
  if t>=2 and g.rocks[i]<g.rockcap(i) and g.mana[i]>=2+g.has(th) and g.roll(12)<getattr(g,'rock_rate',.32):
   g.tax();g.mana[i]-=2+g.has(th);g.enemycast(i);g.rocks[i]+=1;g.stats['rock']+=1
  if t>=3 and not g.graves[i] and g.roll(13)<getattr(g,'grave_rate',.25) and g.mana[i]>=2+g.has(th):
   if g.has(DEN):g.stats['dennick']+=1
   else:
    g.graves[i]=True;g.tax();g.mana[i]-=2+g.has(th);g.enemycast(i)
    if g.has(P):g.stats['priest']+=1
    else:g.units[i].append([4,0,g.has(H),t]);g.alarm()
  if not g.other and g.roll(14)<getattr(g,'spell_rate',.52 if not g.soft else .4) and g.mana[i]>=1+g.has(th):
   g.tax();g.mana[i]-=1+g.has(th);g.enemycast(i);g.stats['routine']+=1
  if g.chiefs[i] and not any(len(u)>4 for u in g.units[i]):g.chiefs[i]=False
 def phase(g,saved):
  g.phased.extend(saved);g.board=[p for p in g.board if p not in saved]
 def wipe(g,destroy):
  g.stats['destroyWipe' if destroy else 'exileWipe']+=1
  g.units=[[],[],[]];g.chiefs=[False]*3
  if not g.creatures():return
  if destroy:
   if g.has(B):g.board.remove(g.permanents(B)[0]);g.stats['boromir']+=1;return
   if g.react([FL,BC,HI,DT,ak]):return
  if CC in g.hand:
   if g.react([CC]):g.phase([p for p in g.creatures() if not g.shroud(p)]);g.board=[p for p in g.board if not p['cre']];return
  if g.react([TP]):g.phase(g.board[:]);g.safe=g.veil=True;return
  if destroy and g.has(PD):
   g.board.remove(g.permanents(PD)[0]);g.board=[p for p in g.board if not p['cre'] or p['human'] or (not p['token'] and 'Artifact' in typ(p['n']))];return
  if destroy and g.has(HA):
   g.board.remove(g.permanents(HA)[0]);g.stats['hajar']+=1
   g.board=[p for p in g.board if not p['cre'] or (not p['token'] and 'Legendary' in typ(p['n']))];return
  g.board=[p for p in g.board if not p['cre']]
 def check(g,i,e):
  if e in g.used or e==4 or e==2 or i!=[0,getattr(g,"control",1),1,2][e]:return
  destroy=e==1 and g.roll(2)<.5
  free=e==0 and g.chiefs[i] and g.roll(3)<.35
  base=[0 if free else 1,4 if destroy else 6,2,3][e]
  if g.lands[i]+(g.rocks[i] if e==1 else 0)<[2,4 if destroy else 6,2,4][e]+g.soft:return
  if e==1 and g.has(V) and base>g.lands[i]:g.stats['lavinia']+=1;return
  cost=base+g.has(th)
  if g.mana[i]<cost:g.stats['noMana']+=1;return
  targets=[p for p in g.creatures() if not g.shroud(p)]
  if e==0 and not targets:return
  g.tax();g.mana[i]-=cost;g.used.add(e)
  if e==3:
   if g.react([sink]):return
   if g.has(E):g.board.remove(g.permanents(E)[0]);g.stats['ranger']+=1;return
   g.enemycast(i)
   if not g.stop(i):g.end='loss_combo'
   return
  target=max(targets,key=lambda p:g.effective_power(p)+5*(p['n'] in [cmd,her,kat,'Kyler, Sigardian Emissary'])) if targets else None
  g.enemycast(i)
  if e==1:
   g.answer_wipe(i,destroy)
   return
  if cost==0 and (g.has(B) or g.has(V)):g.stats['freeStopped']+=1;return
  if target['n']==T:
   if g.mana[i]<2:return
   g.mana[i]-=2
  for p in g.permanents(M):
   if g.ready(p) and not p['tap']:p['tap']=True;g.stats['mother']+=1;return
  if target['n'] in (cmd,kat,her,grem,'Kyler, Sigardian Emissary',I,S,Q):
   n=g.react([LR,GD,sw])
   if n==GD:g.phase([target])
   if n==LR:target['tap']=False
   if n==sw:g.units[i].append([2,1,g.has(H),g.round])
   if n:return
  if not free:g.life+=g.effective_power(target)
  g.board.remove(target)
def names(ns):return '|'.join(sorted(set(ns)))
def run2(seed):
 rows=[]
 for f in range(2):
  for p in range(4):
   g=Game2(seed,f,p);r=g.play()
   rows.append([seed,r[1],r[2],seed%4+1,g.end,r[5],g.minlib,g.last,g.storm,g.mulls,names(g.initial),names(g.drawns),names(n for t,n in g.cast_log),names(g.drops),names(g.landed),names(g.tutored),g.engine_draws[S],g.engine_draws[Q],json.dumps(g.stats)])
 return rows
if __name__=='__main__':
 with multiprocessing.Pool(8) as pool,open(sys.argv[2],'w') as out:
  w=csv.writer(out);w.writerow('seed field profile seat result turn minlib failed_draw peak mulls keep draws cast drops landed tutor Sentinel Queen stats'.split())
  for a in pool.imap(run2,range(int(sys.argv[3]),int(sys.argv[3])+int(sys.argv[1])),chunksize=4):w.writerows(a)
