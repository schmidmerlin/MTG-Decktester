from config import *
PL='Plaza of Heroes'
finishers={jet,grem,ber,ky,FD,ak,stamp,TR}
eng={kat,I,EV,her,'Bloom Tender',KIN,alarm}
draweng={Q,CH,SI,KD,'Beast Whisperer',S,TOR,'Skullclamp','Temur Ascendancy',K}
class Next(Run):
 def __init__(g,s,arm='B4',pilot_mode=False,custom=None):
  g.pilot_mode=pilot_mode
  g.arm=arm;g.diag=Counter();g.windows=[];g.infect=False;g.poison=[0]*3;g.blast=None;g.clue=0;g.namedThisTurn=False;g.silence=False
  super().__init__(s,custom if custom is not None else library(arm))
  g.diag['schema']=2
  for x in g.initial:g.origin(x,'opening')
  g.rem=[sample(s,i) for i in range(3)]
  for d in g.rem:
   for n in d:g.diag['included '+n]+=1
 def cmdprobe(g):
  if g.has(cmd) or 'freeCmd' in g.diag:return
  old=g.lock,g.held
  try:
   g.lock=set();g.held=set()
   if g.payment(cmd):
    g.diag['freeCmd']=g.round
    g.lock,g.held=old
    if not g.payment(cmd):g.diag['cmdReserved']=g.round
   else:
    sources=g.sources(cmd)
    cap=len(g.pool)+sum(max(map(len,o)) for _,o,_ in sources if o)
    generic,cols,hybrid=g.cost_for(cmd)
    symbols=set(g.pool).union(*(set(''.join(o)) for _,o,_ in sources))
    g.diag.setdefault('cmdMiss',{})[str(g.round)]=['quantity' if cap<generic+len(cols)+len(hybrid) else 'colour/restriction',sorted(set(cols)-symbols)]
  finally:g.lock,g.held=old
 def combat_hp(g):return [10-g.poison[i] if g.infect and i in g.live() else x for i,x in enumerate(g.hp)]
 def combat_cd(g):return [0]*3 if g.infect else g.cd[:]
 def iskey(g,p):
  n=p['n']
  if n==cmd:return True
  if n in eng:return len(g.creatures())>=2 or n==her
  if n in draweng:return True
  if n in finishers:return len(g.creatures())>=4
  if n in hasters+[SH]:return any(g.has(x) for x in [kat,I,EV]) or len(g.creatures())>=4
  return any(r.enabled and r.stage!='fertig' and g.obstacle(i)==n for i,r in enumerate(g.rivals))
 def hero(g,t,e):
  g.infect=False;g.blast=None;g.silence=False
  for q in g.board:q.pop('stampBonus',None)
  super().hero(t,e)
  if g.tr.creatures[t]>=4:
   g.diag['stormTurns']+=1
   g.diag.setdefault('firstStorm',t)
   if not g.endcheck():
    opts=[n for n in g.hand if iscre(n)]+([] if g.has(cmd) else [cmd])
    reason='noCreature' if not opts else 'payableHeld' if any(g.payment(n) for n in opts) else 'noPayment'
    g.diag['stormEnd '+reason]+=1
  g.infect=False
 def cast_triggers(g,n):
  super().cast_triggers(n)
  if g.opp<0 and g.turn==1:g.diag['T1 '+n]=1
 def enter_cre(g,p):
  super().enter_cre(p)
  if p['n']==INS:g.clue+=1+int(g.has(T))
 def extra_actions(g):
  if g.clue and g.combat_done and len(g.hand)<=3 and len(g.lib)>6:
   z=g.generic_payment(2)
   if z:g.pay(z);g.clue-=1;g.draw(source=INS);return True
  return super().extra_actions()
 def priority(g,n):
  if n in (EL,EM):return 10 if g.turn<4 else 6
  if n in (INS,ch):return 8 if g.turn<3 else 5
  if n in (ak,TR,stamp):
   ready=[p for p in g.creatures() if not p['tap'] and g.ready(p)]
   return 12 if not g.combat_done and len(ready)>=3 and sum(g.effective_power(p) for p in ready)>=6 else -10
  if n in (SL,TS):return -10
  return super().priority(n)
 def wants(g):
  return list(dict.fromkeys(super().wants()+[x for x in (SL,TS,ak) if x in g.hand and g.creatures()]))
 def special_resolve(g,n):
  if n==SL:g.muted=True;g.diag['silenceOwn']+=1;return True
  if n!=TR:return False
  g.stamp=True;g.infect=True;g.blast=n
  for p in g.creatures():p['buff']+=1;p['trRound']=g.turn
  return True
 def resolve(g,n):
  super().resolve(n)
  if n==stamp and g.stamp:g.blast=n
  if n==ak and g.evasion:g.blast=n
 def assign(g,p,live,hp,cd,groups):
  if g.infect and live:
   return max(live,key=lambda i:(g.strength(p)>=hp[i]+sum(u[0] for u in g.blockers(i,p)),g.threat(i),-hp[i]))
  return super().assign(p,live,hp,cd,groups)
 def attribute(g,p,d,a):
  if g.infect and p.get('trRound')==g.turn:a[TR]=d
  if g.blast==ak and p.get('double'):a[ak]=min(d,g.effective_power(p))
  if g.blast==stamp and p.get('stampBonus'):a[stamp]=min(d,p['stampBonus']*(1+bool(p.get('double'))))
  if p['turn']==g.turn and p['token']!='knight':
   src=[n for n in hasters if g.has(n)]+([LG] if g.shroud(p) else [])+([FD] if p['id'] in g.fx else [])
   for n in src:g.logx['hasteShare'][n]+=d/len(src)
  super().attribute(p,d,a)
 def record_block(g,p,b,d):g.diag['blockedDamage']+=max(0,g.strength(p)-d)
 def select_attack(g,attackers):
  z=super().select_attack(attackers)
  if len(attackers)>=4:
   g.diag['wide']+=1;g.diag['readyFinisher']+=int(bool(g.blast or any(g.has(x) for x in finishers) or any(x in g.hand and g.payment(x,10 if x==FD else 0) for x in finishers)))
  return z
 def mainphase(g):
  if not g.combat_done and SL in g.hand and not g.silenced() and len(g.creatures())>=4 and (any(x in finishers for x in g.hand) or len([x for x in g.hand if iscre(x)])>=3):
   g.held.clear();g.lock.clear()
   z=g.payment(SL)
   if z:g.cast(SL,z)
  super().mainphase()
 def opponent(g,i,e,t):
  g.silence=False
  super().opponent(i,e,t)
 def check(g,i,e):
  r=g.rivals[i]
  if SL in g.hand and r.notice and r.stage=='bereit' and g.round>=r.start and g.react([SL]):
   g.silence=True;g.diag['silenceEnemy']+=1
   if r.enabled and r.line!='Faehigkeit':g.wait(i,SL)
   return
  super().check(i,e)
 def background(g,i,t):
  if not g.silence:super().background(i,t)
 def options(g,kind,ps,des=False):
  # Opposing spell on stack. Evaluate all resources from a single snapshot.
  ids={p['id'] for p in ps};keys={p['id'] for p in ps if g.iskey(p)};tok={p['id'] for p in ps if p['token']}
  opts={};spot=kind=='spot';choices=[sw,fg,den,sink,TP]+([LR,HI,TS] if spot else [])
  old=(g.reacting,g.held,g.lock,getattr(g,'prefer',False))
  try:
   g.reacting=True;g.held=set();g.lock=set()
   if spot and any(not p['tap'] and (g.ready(p) or g.has(SH)) for p in g.permanents(M)):opts[M]=ids
   if des:
    choices.extend([FL,BC,HI,ak])
    if g.has(B):opts[B]={p['id'] for p in ps if p['n']!=B}
    if g.has(PD):opts[PD]={p['id'] for p in ps if p['n']!=PD and (p['human'] or not p['token'] and 'Artifact' in typ(p['n']))}
   for n in dict.fromkeys(choices):
    if n in g.hand and g.payment(n):opts[n]=ids
   if des or spot:
    targets=sorted([p for p in ps if not g.shroud(p)],key=lambda p:(p['id'] in keys,g.effective_power(p)),reverse=True)
    if targets and TS in g.hand and g.payment(TS):opts[TS]={targets[0]['id']}
    leg=[p for p in targets if not p['token'] and 'Legendary' in typ(p['n'])]
    if g.has(PL) and leg:
     q=g.permanents(PL)[0];g.reacting=False
     if not q['tap'] and g.paycost((3,[],[]),[q['id']]):opts[PL]={leg[0]['id']}
  finally:g.reacting,g.held,g.lock,g.prefer=old
  opts={n:v for n,v in opts.items() if v}
  g.tr.window(kind,opts,keys,tok)
  g.windows.append([g.round,kind,len(ids),len(keys),len(opts),sum(bool(v&keys) for v in opts.values()),sum(v==ids for v in opts.values()),sum(keys<=v for v in opts.values()) if keys else 0,sorted(opts),[p['n'] for p in ps if p['id'] in keys]])
  return opts
 def defend(g,ps,opts,i):
  if not opts:return None,set()
  def priority(n):
   keep=sum(3 if g.iskey(p) else 1 for p in ps if p['id'] in opts[n])
   return keep,{M:12,LR:11,TS:10,FL:9,HI:8,BC:7,PD:6,B:5,PL:4,sw:3,fg:3,den:2,sink:2,ak:1,TP:1}.get(n,0)
  n=max(opts,key=priority)
  saved=[p for p in ps if p['id'] in opts[n]]
  if n==M:g.permanents(M)[0]['tap']=True
  elif n in (PD,B):g.board.remove(g.permanents(n)[0])
  elif n==PL:
   q=g.permanents(PL)[0];g.board.remove(q);old=g.held,g.lock;g.held=set();g.lock=set()
   g.pay(g.paycost((3,[],[])));g.held,g.lock=old
  else:
   assert g.react([n])==n,n
   if n==TP:g.phase(g.board[:]);g.veil=True
   if n==LR:saved[0]['tap']=False
   if n==TS:g.life+=2
   if n==sw:g.units[i].append([2,1,False,g.round])
  g.rescue(n,saved)
  return n,opts[n]
 def score_target(g,i,p):
  score=super().score_target(i,p)
  if score<0:return score
  return max(score,110) if p['n']==ber and len(g.creatures())>=4 else score
 def emit(g,i,n):
  if n in g.rem[i]:del g.rem[i][n]
  g.diag['cast '+n]+=1;g.tax();g.enemycast(i)
 def clear(g,i,p):
  r=g.rivals[i];t=g.round
  if r.stock(t)<=0 or g.shroud(p):return
  ward=2*(p['n']==T)+int(g.has(cop) and p['human'] and p['n']!=cop)
  can=[n for n,pos in g.rem[i].items() if n in costs and pos<=7+t and costs[n]+g.has(th)+ward<=g.mana[i] and (n!=UNMAKE or g.hp[i]>3)]
  n=min(can,key=lambda x:g.rem[i][x]) if can else 'OtherExile'
  if n=='OtherExile' and not g.pilot_mode:
   # Stable residual hazard per observed resource slot. Same mix for all arms.
   roll=random.Random(g.seed*100000+313*i+min(r.draws)).random()
   n='OtherDestroy' if roll<.55 else 'OtherExile' if roll<.85 else 'OtherBounce'
  price=costs.get(n,2)+int(g.has(th))+ward
  if price>g.mana[i]:return
  r.spend(t,p['n']);g.mana[i]-=price;g.stats['out']+=1;g.logx['absorbed'][p['n']]+=1;g.emit(i,n)
  if n==RIFT:g.diag['riftSpot']+=1
  if n==UNMAKE:g.hp[i]-=3
  if p not in g.board or g.endcheck():return
  opts=g.options('spot',[p],n in (GIFT,BEAST,TROPHY,'OtherDestroy'))
  if g.defend([p],opts,i)[0]:return
  g.diag['spotLost '+p['n']]+=1;g.board.remove(p)
  if n==SWORDS:g.life+=g.effective_power(p)
  if n in (PATH,TROPHY):g.basic(n==PATH)
  if n in (BEAST,GIFT):g.replacement(n)
  if n==CHAOS:
   if not p['token'] and p['n']!=cmd:g.lib.append(p['n'])
   g.r.shuffle(g.lib)
   if g.lib:
    x=g.lib[-1]
    if land(x) or any(k in typ(x) for k in ['Artifact','Enchantment','Creature']):
     g.lib.pop()
     if land(x):g.playland(x)
     elif iscre(x):
      if not g.has(P):g.enter_cre(g.addperm(x))
     else:g.addperm(x)
  if n in (RIFT,'OtherBounce'):g.bounce(p)
  if p['n']==EV and n in (GIFT,BEAST,TROPHY,'OtherDestroy'):g.restore()
 def replacement(g,n):
  g.nonce+=1
  p=dict(id=g.nonce,n='@replacement',owner='Opponent token',cre=True,human=False,p=3,t=3,turn=g.turn,tap=False,token='replacement',counters=0,buff=0,equip=None,land=False)
  g.board.append(p);g.enter_cre(p)
 def basic(g,tap):
  x=next((x for x in ['Forest','Plains','Island','Mountain'] if x in g.lib),None)
  if x:g.lib.remove(x);g.r.shuffle(g.lib);g.origin(x,'direct');g.addperm(x,tapped=tap)
 def bounce(g,p):
  if not p['token'] and p['n']!=cmd:g.access(p['n'],'return');g.hand.append(p['n'])
 def named_wipe(g,i,t):
  g.namedThisTurn=False
  if len(g.creatures())<3:return
  for n,pos in list(g.rem[i].items()):
   if n not in mass or pos>7+t:continue
   k=7 if n==RIFT else 3 if n==TOX else max(1,9-len(g.creatures())-sum(map(len,g.units)))
   if g.mana[i]<k+g.has(th) or g.has(V) and g.lands[i]<{RIFT:2,TOX:3,ACT:9}[n]:continue
   if n==TOX and g.hp[i]<2:continue
   g.namedThisTurn=True;g.mana[i]-=k+g.has(th);g.used.add(1)
   x=min(g.hp[i]-1,max(g.effective_toughness(p) for p in g.creatures())) if n==TOX else 13
   if n==TOX:g.hp[i]-=x
   g.emit(i,n);g.mass_event(i,n,x);return
 def answer_wipe(g,i,destroy):g.mass_event(i,'destroy' if destroy else 'exile',999)
 def mass_event(g,i,n,x):
  ps=[p for p in g.creatures() if g.effective_toughness(p)<=x or n==RIFT]
  if not ps:return
  kind={ACT:'damage13',RIFT:'bounce',TOX:'minusX'}.get(n,n)
  rep,keep=g.defend(ps,g.options(kind,ps,n in (ACT,'destroy')),i)
  if rep in (sw,fg,den,sink):return
  for j in g.live():
   if n==RIFT and j==i:continue
   g.units[j]=[u for u in g.units[j] if n!=RIFT and u[0]>x]
   if n==RIFT:g.rocks[j]=0;g.enchant[j]=False
   if not g.units[j]:g.chiefs[j]=False
   if g.rivals[j].stage=='Tapper' and not g.units[j]:g.finish(j,'Wipe')
  if rep==TP:return
  for p in g.board[:]:
   if n==RIFT and not p['land']:g.board.remove(p);g.bounce(p)
   elif p['cre'] and p['id'] not in keep and g.effective_toughness(p)<=x:
    g.board.remove(p)
    if p['n']==EV and n!='exile':g.restore()
 def results(g):
  row=super().results()
  assert not g.soft and len(g.testdeck) in (99,108)
  assert sum(g.tr.spells.values())>=sum(g.tr.creatures.values())
  for t,k,c,u,o,key,full,allkeys,names,targets in g.windows:
   assert t<=row[2] and key<=o and full<=o and len(names)==o and len(targets)==u
  g.diag['oppCmd']=g.commander_opportunity or 0
  g.diag['stormUsed']=sum(sum(c.values()) for t,c in g.diag.get('manaUsed',{}).items() if t!='opponent' and g.tr.creatures[int(t)]>=4)
  return row+[dict(g.diag),g.windows,g.arm]
def seed_for(j,base):return base+8*(j//4)+j%4
def pilot():
 with open('../Pilot.jsonl','x') as out:
  for j in range(80):
   s=seed_for(j,87100000)
   row=Next(s,pilot_mode=True).results()
   print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
if __name__=='__main__':pilot()
