import sim,functools,sys,csv,multiprocessing,statistics
for f in ['iscre','human','mv_cost','power','toughness','spellcols','typ','oracle','mv','land','landopt']:
 setattr(sim,f,functools.cache(getattr(sim,f)))
from sim import *
assert len(set(main))==99 and sum(map(land,main))==36 and sum(map(iscre,main))==33
events=[[(25,5,5,10),(25,15,30,5),(15,25,10,10),(15,5,25,35)],[(20,5,5,5),(25,10,20,5),(15,20,10,5),(15,5,15,20)]]
blocks=[[(40,15,10),(15,8,2),(25,10,25),(10,8,2)],[(40,10,5),(13,6,1),(25,8,17),(8,6,1)]]
atk=[[70,15,45,10],[50,10,30,5]]
def pick(r,weights):
 for j,w in enumerate(weights):
  r-=w
  if r<0:return j
 return len(weights)
kat='Katilda, Dawnhart Prime';her='Heronblade Elite';grem="Greymond, Avacyn's Stalwart";th='Thalia, Guardian of Thraben';ak="Akroma's Will";sink='Sink into Stupor';sw='Swan Song';king='Aragorn, King of Gondor'
class Trial(Game):
 guard=True
 def __init__(g,seed,soft,prof,seat,trace=False):
  super().__init__(getattr(g,'deck',main),seed,trace);g.seed=seed;g.soft=soft;g.prof=prof;g.seat=seat;g.life=40;g.units=[[],[],[]];g.used=set();g.flags=collections.Counter();g.mana=[0]*3;g.lands=[0]*3;g.end='open';g.damaged=False;g.evasion=False;g.counter=False;g.libraryloss=False;g.storm=0;g.md=0;g.t4=0;g.made=0;g.protected=False
 def draw(g,k=1,source=None):
  if k>len(g.lib):g.libraryloss=True
  super().draw(k,source)
 def playland(g,n):
  g.life-=int(n in FETCH)+2*int(n in SHOCK)+3*int(n in MDFC);g.md+=n in MDFC
  super().playland(n)
  if n in ('Bountiful Promenade','Rejuvenating Springs') and len(g.live())<2:g.board[-1]['tap']=True
 def pay(g,plan):
  src,u,_,_=plan
  for i in u:
   p=src[i][0]
   if p:
    g.life-=p['n'] in ('City of Brass','Mana Confluence')
    if p['cre']:g.flags['tap']+=1
  super().pay(plan)
 def priority(g,n):
  if n==cmd:return 9.5
  if n in [kat,her,'Bloom Tender','Elven Chorus','Inga and Esika']:return 10.5 if len(g.hand)>1 else 6
  if n in ['Kindred Discovery','Mass Appeal'] and len(g.humans())>=3:return 11
  if n==ak:return 12 if not g.combat_done and sum(g.ready(p) and not p['tap'] for p in g.creatures())>=4 else -10
  if n in ['Kyler, Sigardian Emissary',grem] and len(g.humans())>=3:return 11
  if n in ['Samut, Hazoret\'s Champion','Rising of the Day'] and g.creatures():return 8
  if n=='The Queen of Dale':return 7
  if n=='Containment Priest' and any(x in g.hand for x in ["Green Sun's Zenith",'Finale of Devastation']):return -1
  return super().priority(n)
 def extra_actions(g):
  if False and g.has('Captain Sisay'):
   p=g.permanents('Captain Sisay')[0]
   if not p['tap'] and (g.ready(p) or g.has(SH)):
    for n in ([grem,'Kyler, Sigardian Emissary'] if len(g.humans())>=4 else [])+[kat,'Inga and Esika',SH,'Jetmir, Nexus of Revels',TOR,'Torens, Fist of the Angels',king,'Éowyn, Shieldmaiden']:
     if n in g.lib:
      p['tap']=True;g.tutored.add(n);g.lib.remove(n);g.hand.append(n);g.logx['tutor']['Captain Sisay']+=1;g.r.shuffle(g.lib);return True
  return super().extra_actions()
 def xtarget(g,n):
  if n=="Green Sun's Zenith":
   for x in (5,3,2,1):
    if g.payment(n,x):return x
  return super().xtarget(n)
 def live(g):return [i for i,h in enumerate(g.hp) if h>0]
 def damage(g,d,commander=False):
  if g.live():g.hp[g.live()[-1]]-=d
 def react(g,choices):
  for n in choices:
   if n not in g.hand:continue
   plan=g.payment(n)
   if plan:
    g.pay(plan);g.hand.remove(n);g.cast_log.append((g.turn,n));g.cast_triggers(n);g.say('answer '+n);return n
 def enemycast(g):
  if g.has('Esper Sentinel'):g.draw(source='Esper Sentinel')
  if g.has('The Queen of Dale'):
   g.draw(source='The Queen of Dale')
   if g.hand:
    n=min(g.hand,key=g.bottom_score);g.hand.remove(n)
    if not land(n):g.token()
 def stop(g,i):
  a=g.react([sw,sink])
  if a==sw:g.units[i].append([2,1,False,g.turn])
  return bool(a)
 def cast(g,n,plan):
  g.safe=any(src and ((src['n']=='Paths of the Dead' and human(n) and iscre(n)) or (src['n']=='Delighted Halfling' and 'Legendary' in typ(n) and v!='C')) for i,v in plan[1].items() for src in [plan[0][i][0]])
  super().cast(n,plan)
 def resolve(g,n):
  if g.counter and not g.muted and not g.silenced() and not g.safe and g.mana[getattr(g,"control",1)]>=2+g.has(th) and g.hp[getattr(g,"control",1)]>0:
   g.counter=False;g.tax();g.used.add(2);g.mana[getattr(g,"control",1)]-=2+g.has(th);g.enemycast(getattr(g,"control",1));g.flags['counter']+=1
   g.protect('counter')
   if not g.stop(getattr(g,"control",1)):g.say('countered '+n);return
  if hasattr(g,'blast') and n in ["Akroma's Will",'Triumph of the Hordes']:g.blast=n
  if n==TOR:g.ringguard=True;g.ring=0
  if n==ak:g.evasion=True;g.protected=g.has(cmd)
  super().resolve(n)
  if n=="Green Sun's Zenith":g.lib.append(n);g.r.shuffle(g.lib)
 def endcheck(g):
  if g.end!='open':return True
  if (g.life<=0 or g.libraryloss) and not g.live():g.end='draw'
  elif g.life<=0 or g.libraryloss:g.end='loss_draw' if g.libraryloss else 'loss_life'
  elif not g.live():g.end='win'
  return g.end!='open'
 def combat(g):
  a=[p for p in g.creatures() if not p['tap'] and (g.ready(p) or p.get('haste')) and g.effective_power(p)>0]
  if hasattr(g,"select_attack"):a=g.select_attack(a)
  g.attacking(a)
  if g.has('Kindred Discovery'):
   limit=max(0,len(g.lib)-g.buffer())
   if sum(p['human'] for p in a)>limit:g.stats['limit']+=1
   a=[p for p in a if not p['human']]+sorted([p for p in a if p['human']],key=lambda p:(p['n']==king and g.monarch,g.effective_power(p)),reverse=True)[:limit]
  g.numattack=len(a)
  if g.has('Kindred Discovery'):g.draw(sum(p['human'] for p in a),source='Kindred Discovery')
  unblock=g.protected or (g.monarch and any(p['n']==king for p in a))
  hp=g.combat_hp();cd=g.combat_cd();groups=[[],[],[]]
  for p in sorted(a,key=lambda p:(p['n']==cmd,g.effective_power(p)),reverse=True):
   live=[i for i in g.live() if hp[i]>0 and cd[i]<21]
   if not g.live():break
   i=g.assign(p,live,hp,cd,groups) if hasattr(g,"assign") else p.get('defender',(live or g.live())[-1]);d=g.effective_power(p)*(1+bool(p.get('double') or p.get('king_transformed')))
   groups[i].append((p,d));hp[i]-=d
   if p['n']==cmd and not g.infect:cd[i]+=d
   if not (p.get('vigilance') or g.jet()>=1 or g.has('Inga and Esika') or (p['human'] and g.has(grem)) or (not p['token'] and 'Vigilance' in oracle(p['n']))):p['tap']=True
  dead=[]
  for i,group in enumerate(groups):
   available=[u for u in g.units[i] if not u[2] and not unblock]
   if any(p['n']==king for p in a) and available:available.pop()
   for p,d in group:
    choices=[u for u in available if (u[1] or not (g.evasion or p['n']=='Birds of Paradise')) and not (g.has('Delney, Streetwise Lookout') and not g.orb and not g.has('Humility') and g.effective_power(p)<=2 and u[0]>=3)]
    blocked=0;u=max(choices,key=lambda u:u[0]) if choices else None
    if p['n']=='Professional Face-Breaker' and len(choices)<2:u=None
    if u and (u[0]>=g.effective_toughness(p) or hp[i]<=0 or cd[i]>=21 or d>=5):
     if g.has('Reconnaissance'):
      from reconnaissance_rules import withdraw_at_block
      if withdraw_at_block(g,p,u,d,i):
       available.remove(u)  # still blocking; cannot block another attacker
       hp[i]+=d  # undo provisional damage allocation
       if p['n']==cmd and not g.infect:cd[i]-=d
       continue
     blocked=u[0];available.remove(u);g.flags['block']+=1
     if d>=u[0] or g.has('Ohran Frostfang'):g.units[i].remove(u)
     if p['n']!='Toski, Bearer of Secrets' and not p.get('king_transformed') and u[0]>=g.effective_toughness(p) and not (p.get('double') and d//2>=u[0] or g.first(p) and d>=u[0]):dead.append(p)
     d=max(0,d-u[0]) if p['token']=='knight' or p['n']=='Neheb, Dreadhorde Champion' or g.jet()>=2 or g.stamp else 0
    if blocked:g.record_block(p,blocked,d)
    if d:
     g.connect(i,p)
     g.khit(i,p,d,blocked)
     if g.forth_cast:g.monarch=True
     if p['n'] in (PD,king,'Dennick, Pious Apprentice') or g.protected or (g.has(grem) and p['human']):g.life+=d
     g.blocked=blocked;g.recordhit(i,p,d)
     if g.infect:
      g.poison[i]+=d
      if g.poison[i]>=10:g.hp[i]=0
     else:g.hp[i]-=d
     if p['n']==cmd and not g.infect:
      g.cd[i]+=d
      if g.cd[i]>=21:g.hp[i]=min(0,g.hp[i])
  for p in dead:
   if g.turn<=4:g.stats['earlyAttackToken' if p['token'] else 'earlyAttackCard']+=1
   g.board.remove(p)
   if hasattr(g,'creature_died'):g.creature_died(p)
 def opponent(g,i,e,t):
  g.startenemy(i,t)
  if not g.has('Intruder Alarm'):
   for u in g.units[i]:u[2]=False
  g.check(i,e);g.pool=[]
  if not g.endcheck():g.background(i,t)
  if g.endcheck():return
  r=random.Random(g.seed*10000+t*100+10+i)
  avail=[p for p in g.creatures() if not p['tap']]
  g.remove(i,t);avail=[p for p in avail if not p['tap']]
  redirected=False
  for j,u in enumerate(g.units[i][:]):
   if t<3+g.soft or u[2] or (u[3]>=t and not g.has(CR)) or r.randrange(100)>=atk[g.soft][g.prof]:continue
   if not redirected and hasattr(g,"divert") and g.divert(i,j,u,avail):
    redirected=True;continue
   if getattr(g,'ringguard',False) or getattr(g,'veil',False):g.guarded(u,avail);continue
   u[2]=True
   options=[p for p in avail if (not u[1] or p['n']=='Birds of Paradise') and (g.effective_toughness(p)>u[0] or g.life<=8 or p['token'])]
   if t<=4 and getattr(g,'guard4',False):
    safe=[p for p in options if g.effective_toughness(p)>u[0] or g.first(p) and g.effective_power(p)>=u[0]]
    if len(safe)<len(options):g.stats['avoidBlock']+=1
    options=safe
   if options:
    p=max(options,key=lambda p:(g.effective_toughness(p)>u[0],g.effective_power(p)));avail.remove(p)
    if p['n']==PD:g.life+=g.effective_power(p)
    if g.effective_power(p)>=u[0]:g.units[i].remove(u)
    if p['n']!='Toski, Bearer of Secrets' and not p.get('king_transformed') and g.effective_toughness(p)<=u[0] and not (g.first(p) and g.effective_power(p)>=u[0]):
     if t<=4:g.stats['earlyBlockToken' if p['token'] else 'earlyBlockCard']+=1
     g.board.remove(p)
     if hasattr(g,'creature_died'):g.creature_died(p)
   elif not getattr(g,"safe",False):g.incoming(u[0])
  b=pick(random.Random(g.seed*10000+t*100+20+i).randrange(100),blocks[g.soft][g.prof])
  if g.hp[i]>0 and t>=2 and b<3:g.units[i].append([4 if b==2 else 2,int(b==1),g.has('Thalia, Heretic Cathar'),t])
  if g.hp[i]>0 and t>=2 and b<3:g.alarm()
 def hero(g,t,e):
  g.ringguard=g.veil=False
  if g.has(TOR):g.life-=g.ring
  if g.endcheck():return
  g.turn=t;g.pool=[];g.used_land=g.combat_done=g.forth_cast=False
  g.counter=e==2 and 2 not in g.used and g.lands[getattr(g,"control",1)]>=2+g.soft
  for p in g.board:p.update(tap=p['tap'] and p['cre'] and g.has('Intruder Alarm'),buff=0,double=False,haste=False,vigilance=False)
  if g.has("Herald's Horn") and len(g.lib)>g.buffer()+8 and iscre(g.lib[-1]) and human(g.lib[-1]):g.hand.append(g.lib.pop())
  g.draw();g.say(str(t)+' '+str(g.hand));g.choose_land();g.reserve();g.mainphase();g.pool=[]
  if not g.endcheck() and g.has('Éowyn, Shieldmaiden') and any(p['turn']==t and p['n']!='Éowyn, Shieldmaiden' for p in g.humans()):
   for _ in range(1+int(g.has('Roaming Throne'))+int(g.has('Annie Joins Up'))):
    g.token('knight');g.token('knight')
    if len(g.humans())>=6:g.draw(source='Eowyn')
  if not g.endcheck():g.combat()
  g.combat_done=True
  if not g.endcheck():g.mainphase()
  g.pool=[];g.counter=False
  g.board=[p for p in g.board if not p.get('temp')]
  if g.monarch and not g.endcheck():
   if g.lib:g.logx['extra']['Forth Eorlingas!']+=1
   g.draw()
  while len(g.hand)>7:g.hand.remove(min(g.hand,key=g.bottom_score))
  for p in g.board:p.update(buff=0,double=False,haste=False,vigilance=False)
  g.evasion=g.protected=False
  if t==4:g.t4=sum(p['land'] for p in g.board)
  g.storm=max(g.storm,sum(k==t and iscre(n) for k,n in g.cast_log))
  g.say(str((g.life,g.hp,g.cd,len(g.creatures()))))
 def play(g):
  order=[-1,0,1,2];order=order[-g.seat:]+order[:-g.seat]
  for t in range(1,101):
   g.lastturn=t
   if hasattr(g,"select_control"):g.select_control()
   e=4 if t==1 else pick(random.Random(g.seed*10000+t*100).randrange(100),events[g.soft][g.prof])
   for i in order:
    if g.pending:g.draw(source='Arcane Denial');g.pending=False
    if i==-1:g.hero(t,e)
    elif i in g.live():g.opponent(i,e,t)
    if g.endcheck():break
   if g.endcheck():break
  h=g.initial
  return [g.seed,3.5 if g.soft else 4,['Aggro','Control','Board','Combo'][g.prof],g.seat+1,g.end,t,g.mulls,sum(map(land,h)),sum(n in MDFC for n in h),sum(map(iscre,h)),sum(not land(n) and mv(n)<=2 for n in h),sum(n in ACCEL and mv(n)<=2 and n!="Green Sun's Zenith" for n in h),sum(n in DRAW for n in h),g.md,g.t4,g.commander_turn or 0,g.storm,sum(g.engine_draws.values()),*[g.flags[x] for x in 'tap removal counter resolved combo block'.split()]]
def batch(s):
 return [Trial(s,f,p,s%4).play() for f in range(2) for p in range(4)]
if __name__=='__main__':
 Trial.guard= len(sys.argv)<3
 with multiprocessing.Pool(8) as pool,open("Serie.csv" if Trial.guard else "Vergleich.csv",'w') as out:
  w=csv.writer(out);w.writerow('seed field profile seat result round mulligans lands mdfc creatures mv12 ramp draw mdfcPlayed lands4 cmdCast peak extraDraws taps removal counter wipe combo blocks'.split())
  for rows in pool.imap(batch,range(int(sys.argv[1])),chunksize=8):w.writerows(rows)
