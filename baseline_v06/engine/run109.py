from events107 import *
from trackers import Tracking
deck=pool+['Forest','Plains']
assert len(deck)==108 and sum(map(landopt,deck))==41
K='Kutzil, Malamet Exemplar';SI='Captain Sisay';GL='Glimpse of Nature';GS="Green Sun's Zenith";FD='Finale of Devastation';CRAD="Gaea's Cradle";CITY='Three Tree City';KIN='Kinnan, Bonder Prodigy';LG='Lightning Greaves';CH='Chulane, Teller of Tales';NH='Noble Hierarch'
hasters=[CR,'Temur Ascendancy',"Samut, Hazoret's Champion"]
special={kat,her,EV,I,'Bloom Tender',KIN,CRAD,cmd,SI,KD,CH,'Beast Whisperer',Q,S,TOR,'Skullclamp',K,jet,ky,grem,'Temur Ascendancy',alarm}
def split(*groups):
 z=Counter();ls=[list(dict.fromkeys(x)) for x in groups if x]
 for group in ls:
  for n in group:z[n]+=1/(len(group)*len(ls))
 return z
class Run(Monitor):
 def __init__(g,s,d=None):
  g.tr=Tracking();super().__init__(s,d or deck[:]);assert not g.soft
  g.seencast=set();g.firsthandturn={x:1 for x in g.initial+[cmd]};g.played={};g.landuse=set();g.floats=[];g.incomingDamage=0
  g.removed=[[],[],[]];g.enchant=[False]*3;g.lostengine=[None]*3;g.phaseSource=None;g.veil=g.ringguard=False
  g.once=set();g.attackBonus=None;g.blocked=0;g.extraCost=None;g.lastSpell=None;g.round=1;g.didKat=False
 def origin(g,n,kind):
  if hasattr(g,'diag'):g.diag.setdefault('origins',{}).setdefault(kind,{}).setdefault(n,max(1,g.round))
 def access(g,n,kind='other'):
  g.origin(n,kind);g.firsthandturn.setdefault(n,max(1,g.round))
 def draw(g,k=1,source=None):
  for x in g.lib[-k:] if k>0 else []:g.access(x,'engine' if source else 'draw')
  super().draw(k,source)
 def cast_triggers(g,n):
  g.played.setdefault(n,g.round)
  if g.opp<0:g.tr.cast(g.round,iscre(n))
  if g.has(th) and not iscre(n):g.logx['selftax'][th]+=1
  super().cast_triggers(n)
 def playland(g,n):
  g.origin(n,'fetch' if getattr(g,'fetching',False) else 'ramp' if g.lastSpell in ["Nature's Lore",'Three Visits','Farseek','Skyshroud Claim'] else 'land')
  if not getattr(g,'fetching',False) and (n in g.drops or n in g.firsthandturn and n not in g.landuse):
   g.landuse.add(n);g.played.setdefault(n,g.round)
  g.fetching=n in FETCH
  super().playland(n);g.fetching=False
  if n in ['Sea of Clouds','Spectator Seating','Spire Garden'] and len(g.live())<2:g.board[-1]['tap']=True
 def hero(g,t,e):
  g.unblock=False;g.seencast=set();g.incomingDamage=0;g.phaseSource=None;g.didKat=False;g.unblock=False
  for p in g.board+g.phased:
   if not g.has(alarm):p.pop('alarm',None)
  super().hero(t,e)
 def opponent(g,i,e,t):
  g.seencast=set();g.pool=[];g.round=t;g.unblock=False
  super().opponent(i,e,t);g.pool=[]
 def alarm(g):
  if g.has(alarm):
   for p in g.creatures():
    if p['tap']:p['alarm']=True
  super().alarm()
 def cost_for(g,n,x=0):
  if g.extraCost:return g.extraCost
  return super().cost_for(n,x)
 def paycost(g,cost,exclude=()):
  g.extraCost=cost;lock=g.lock;g.lock=lock|set(exclude)
  try:return g.payment(sw)
  finally:g.extraCost=None;g.lock=lock
 def factors(g,p,out):
  n=p['n'];k=len(out)
  if p['land']:
   if n==CRAD:
    cs=g.creatures();return [split([CRAD],[q['owner']] if 'owner' in q else []) if j else Counter() for j,q in enumerate(sorted(cs,key=lambda a:bool(a['token'])))]
   return [split([p['ramp']]) if 'ramp' in p else Counter()]*k
  bonus=int(g.has(KIN) and k>1)
  deps=[];new=[];own=[]
  if p['cre']:
   if 'owner' in p:deps.append([p['owner']])
   if p['turn']>=g.turn and p['token']!='knight':
    new=[x for x in hasters+[SH] if g.has(x)]
    if g.shroud(p):new.append(LG)
    if p.get('haste'):new.append(FD)
   if p.get('alarm'):deps.append([alarm])
   if n in DORK and n not in (kat,I):own=[n]
   if k-bonus==1:
    if p['human'] and g.has(kat) and out[0] in (('GW' if p['token']=='twotone' else 'R' if p['token']=='knight' else 'W') if p['token'] else spellcols(n)):own.append(kat)
    if g.has(EV):own.append(EV)
    if g.has(I) and g.lastSpell and iscre(g.lastSpell):own.append(I)
  else:own=[n]
  if not own:own=[I] if g.has(I) else [n]
  rows=[split(own,new,*deps)]*(k-bonus)
  if bonus:rows.append(split([KIN]))
  return rows
 def credit(g,r):
  if g.round<8:g.logx['mana'].update(r)
  g.logx['manaFull'].update(r)
  g.tr.pay(g.round,r,g.opp<0)
 def protect(g,kind,target=None):
  # Query the same board, mana pool and hand independently for every alternative.
  opts={};tokens=set();keys=set()
  stack=[sw,fg,den,sink];plaza='Plaza of Heroes'
  bodies=[target] if target else g.creatures()
  ids={p['id'] for p in bodies}
  old=(g.reacting,g.lock,g.held,g.prefer if hasattr(g,'prefer') else False,g.extraCost)
  try:
   g.reacting=True;g.lock=set();g.held=set()
   if kind in ('damage','drain','counter','attack'):
    choices=stack if kind=='counter' else [TP]
    for n in choices:
     if n in g.hand and g.payment(n):opts[n]={0}
   else:
    if not bodies:return
    for p in bodies:
     if p['token']:tokens.add(p['id'])
     elif p['n'] in special or any(r.enabled and r.stage!='fertig' and g.obstacle(i)==p['n'] for i,r in enumerate(g.rivals)):keys.add(p['id'])
    choices=stack+[TP]
    if kind=='destroy':
     choices+=[FL,BC,HI]
     if g.has(B):opts[B]={p['id'] for p in bodies if p['n']!=B}
     if g.has(PD):opts[PD]={p['id'] for p in bodies if p['n']!=PD and (p['human'] or not p['token'] and 'Artifact' in typ(p['n']))}
    if kind=='spot':
     choices+=[HI,LR]
     if any(not q['tap'] and (g.ready(q) or g.has(SH)) for q in g.permanents(M)):opts[M]=ids
    if kind in ('destroy','spot'):
     for q in g.permanents(plaza):
      if q['tap']:continue
      legend=[p for p in bodies if not p['token'] and not g.shroud(p) and 'Legendary' in typ(p['n'])]
      if legend:
       g.reacting=False
       try:
        if g.paycost((3,[],[]),[q['id']]):opts[plaza]={legend[0]['id']}
       finally:g.reacting=True
    for n in choices:
     if n in g.hand and g.payment(n):opts[n]=ids
   g.tr.window(kind,opts,keys,tokens)
  finally:g.reacting,g.lock,g.held,g.prefer,g.extraCost=old
 def pay(g,plan):
  src,u,rem,spent=plan
  old=list(g.pool);coins=list(zip(old,g.floats));assert len(coins)==len(old)
  pending=[]
  for j,o in u.items():
   p=src[j][0]
   if p:
    rows=g.factors(p,o)
    assert len(rows)==len(o)
    pending+=list(zip(o,rows))
    if p.get('alarm'):p.pop('alarm')
  total=coins+pending;keep=[]
  for c in reversed(rem):
   idx=next(i for i in reversed(range(len(total))) if total[i][0]==c)
   keep.append(total.pop(idx))
  g.floats=[x[1] for x in reversed(keep)]
  for colour,r in total:
   assert not r or abs(sum(r.values())-1)<1e-6
   g.credit(r)
   if hasattr(g,'diag'):g.diag.setdefault('manaUsed',{}).setdefault(str(g.round) if g.opp<0 else 'opponent',Counter())[colour]+=1
  super().pay(plan)
 def cast(g,n,plan):
  g.lastSpell=n
  super().cast(n,plan);g.lastSpell=None
 def react(g,ch):
  old=g.lastSpell;g.lastSpell=None
  a=super().react(ch);g.lastSpell=old
  if a==TP:g.phaseSource=TP
  return a
 def tree(g):
  if not g.has(CITY) or len(g.humans())<4 or not any(not land(x) for x in g.hand+[cmd] if not g.has(x)):return False
  p=g.permanents(CITY)[0]
  if p['tap'] or p['id'] in g.lock|g.held:return False
  plan=g.paycost((2,[],[]),[p['id']])
  if not plan:return False
  want=Counter(c for n in g.hand+([] if g.has(cmd) else [cmd]) if not land(n) for c in mv_cost(n) if c in 'WURG')
  if not want:return False
  g.pay(plan);p['tap']=True
  c=want.most_common(1)[0][0]
  for j,q in enumerate(sorted(g.humans(),key=lambda x:bool(x['token']))):
   g.pool.append(c);g.floats.append(split([CITY],[q['owner']] if 'owner' in q else []) if j>=3 else Counter())
  return True
 def glimpse_ok(g):
  plan=g.payment(GL)
  if not plan:return False
  opts=[n for n in g.hand if iscre(n)]+([] if g.has(cmd) else [cmd])
  if len(opts)<2:return False
  old=g.pool;changed=[];board=g.board;nonce=g.nonce
  try:
   g.board=board[:]
   def use(pl):
    g.pool=pl[2][:]
    for j in pl[1]:
     p=pl[0][j][0]
     if p:changed.append(p);p['tap']=True
   use(plan)
   opts.sort(key=lambda x:(x not in (kat,EV,I,SH) if g.has(SH) or g.haste() else False,mv(x)))
   for n in opts:
    a=g.payment(n)
    if not a:continue
    use(a);g.addperm(n)
    if g.has(alarm):
     for p in g.creatures():
      if p in changed:p['tap']=False
    return any(g.payment(x) for x in opts if x!=n)
   return False
  finally:
   for p in changed:p['tap']=False
   g.board=board;g.pool=old;g.nonce=nonce
 def priority(g,n):
  if n==GL:return 11 if len(g.lib)>g.buffer()+18 and g.glimpse_ok() else -5
  if n==SH:return 10 if not g.haste() and any(g.has(x) or x in g.hand for x in [I,EV,kat,SI,her,'Bloom Tender',M]) else 3
  if n==A and (any(g.enchant) or any(r.stage=='Artefakt' for r in g.rivals)):return 10
  if n in (GS,FD) and g.has(P):
   if n==FD and g.creatures() and g.payment(FD,10) and not g.combat_done:return 14
   if not getattr(g,'read_only',False) and n in g.hand and g.payment(n,g.xtarget(n)) and any(iscre(x) and mv(x)<=g.xtarget(n) and (n==FD or 'G' in spellcols(x)) for x in g.lib):g.once.add('block '+n)
   return -10
  if n==P and (GS in g.hand or FD in g.hand) and g.turn>=4 and g.payment(P):
   if any(r.notice and r.kind=='Friedhof' for r in g.rivals):return 8
   if not getattr(g,'read_only',False):g.once.add('hold')
   return -1
  if n==K and g.creatures() and (len(g.creatures())>=4 or g.has(cmd)):return 8.5
  if n==SI and (g.haste() or g.has(SH)):return 9
  return super().priority(n)
 def tutor(g,n):
  if n in (FD,GS) and g.has(P):return
  super().tutor(n)
 def sisay(g):
  if not g.has(SI):return False
  p=g.permanents(SI)[0]
  if p['tap'] or not(g.ready(p) or g.has(SH)):return False
  order=[];nc=len(g.creatures())
  if nc>=6:order+=[jet,ky,grem]
  if nc>=3 and not g.used_land:order+=[CRAD]
  if nc>=4 and 1 not in g.used and not any(g.has(x) or x in g.hand for x in (B,PD,FL,HI,TP)):order+=[B]
  if not any(g.has(x) for x in [kat,I,EV]):order+=[kat,I]
  if not g.haste() and not g.has(SH):order.append(SH)
  if not any(g.has(x) for x in [CH,Q,K,TOR,KD,S]):order+=[Q,TOR,CH]
  if nc>=4:order+=[K,ky,grem]
  order+=[CRAD,kat,I,K,jet,TOR,'Torens, Fist of the Angels',B,SI,Q,CH,DEN,V]
  for x in order:
   if x in g.lib and 'Legendary' in typ(x):
    p['tap']=True;g.tutored.add(x);g.lib.remove(x);g.access(x,'tutor');g.hand.append(x);g.logx['tutor'][SI]+=1;g.r.shuffle(g.lib);return True
  return False
 def extra_actions(g):
  if not g.used_land and any(landopt(x) for x in g.hand) and g.choose_land():return True
  if g.sisay():return True
  if g.has(LG) and not g.haste() and not g.has(SH):
   targets=[p for p in g.creatures() if not p['tap'] and p['turn']==g.turn and (p['n'] in DORK or p['n']==SI or g.has(EV) or g.has(I) or g.has(kat) and p['human'])]
   if targets and not any(g.shroud(p) for p in targets):
    g.greaves_id=max(targets,key=lambda q:(q['n']==SI,q['n']==her))['id'];return True
  if g.tree():return True
  if g.kin():return True
  if g.katbuff():return True
  return super().extra_actions()
 def kin(g):
  if not g.has(KIN) or g.has(P) or not g.has(SH) or any(iscre(x) for x in g.hand) or len(g.lib)<12:return False
  h=g.permanents(SH)[0]
  if h['tap'] or h['id'] in g.lock|g.held:return False
  plan=g.paycost((3,['G','U'],[]),[h['id']])
  if not plan:return False
  g.pay(plan);h['tap']=True
  g.credit({SH:2})
  if hasattr(g,"diag"):g.diag.setdefault("manaUsed",{}).setdefault(str(g.round),Counter())["ShangChi"]+=2
  top=g.lib[-5:];del g.lib[-5:]
  candidates=[x for x in top if iscre(x) and not human(x)]
  if candidates:
   x=max(candidates,key=mv);top.remove(x);g.enter_cre(g.addperm(x))
  g.r.shuffle(top);g.lib[:0]=top
  return True
 def katbuff(g):
  if g.didKat or g.combat_done or not g.has(kat) or len(g.humans())<6 or not g.has(SH) or any(iscre(n) for n in g.hand):return False
  a=g.permanents(kat)[0];h=g.permanents(SH)[0]
  if a["id"] in g.lock|g.held or h["id"] in g.lock|g.held or a["tap"] or h["tap"]:return False
  plan=g.paycost((3,[],[]),[a['id'],h['id']])
  if not plan:return False
  # Shang-Chi gives two of one colour. Pay the second coloured pip separately.
  plan=g.paycost((3,['W'],[]),[a['id'],h['id']])
  if not plan:return False
  g.pay(plan);a['tap']=h['tap']=True;g.didKat=True
  g.credit({SH:2})
  if hasattr(g,"diag"):g.diag.setdefault("manaUsed",{}).setdefault(str(g.round),Counter())["ShangChi"]+=2
  for p in g.creatures():p['counters']+=1
  return True
 def ktarget(g,targets):
  if g.has(K) and not g.combat_done and g.opp<0:
   alt=[p for p in targets if g.ready(p) and not p['tap'] and g.effective_power(p)==p['p'] and any(not g.blockers(i,p) for i in g.live())]
   if alt:return alt
  return targets
 def assign(g,p,live,hp,cd,groups):
  i=super().assign(p,live,hp,cd,groups)
  if g.has(K) and not g.full and g.effective_power(p)>p['p'] and hp[i]>g.strength(p):
   lanes=[j for j in live if not g.blockers(j,p) and not any(g.effective_power(q)>q['p'] for q,_ in groups[j])]
   if lanes:return max(lanes,key=g.threat)
  return i
 def khit(g,i,p,d,b):
  if g.has(K) and g.effective_power(p)>p['p']:
   first=max(0,g.effective_power(p)-b) if p.get('double') or g.first(p) else 0
   for step,count in enumerate([first,d-first]):
    if count>0 and (i,step) not in g.hit and (not step or first<g.hp[i] and (p['n']!=cmd or g.cd[i]+first<21)):
     g.hit.add((i,step));g.draw(source='Kutzil')
 def attacking(g,a):
  g.attackBonus=a[0]['id'] if len(a)==1 and g.has(NH) else None
  super().attacking(a)
 def attribute(g,p,d,a):
  g.logx['damage'][p.get('owner',p['n'])]+=d
  if g.attackBonus==p['id']:a[NH]=min(d,1+int(bool(p.get('double'))))
  if g.blocked and g.jet()>=2 and p['token']!='knight':a[jet]=d
  for n,x in a.items():
   if n!=p.get('owner',p['n']):g.logx['enabled'][n]+=x
 def recordhit(g,i,p,d):
  g.realhp[i]-=d;super().recordhit(i,p,d)
 def damage(g,d,commander=False):
  if g.live():g.logx['damage'][cmd]+=d
  super().damage(d,commander)
 def tax(g):
  if g.has(th):g.logx['denied'][th]+=1
 def taxroutine(g,i):pass
 def mainphase(g):
  g.unblock=False
  super().mainphase()
  if g.has(LG) and g.combat_done:
   choices=g.creatures()
   if choices:g.greaves_id=max(choices,key=lambda p:(p['n'] in (kat,I,EV,SI,jet,ky),p['n'] in special,g.effective_power(p)))['id']
 def select_attack(g,a):
  g.phaseSource=None
  return super().select_attack(a)
 def rockcap(g,i):return {'Artefakte':3,'Ramp':2}.get(g.rivals[i].kind,1)
 def startenemy(g,i,t):
  super().startenemy(i,t)
  for n in g.removed[i]:g.logx['denied'][n]+=1
  if g.enchant[i]:
   r=g.rivals[i]
   if r.draws:r.draws=[v-1 for v in r.draws]
 def background(g,i,t):
  before=g.rocks[i];super().background(i,t)
  if g.rocks[i]>before and g.removed[i]:g.removed[i].pop(0)
  if t>=3 and not g.enchant[i] and g.mana[i]>=3+g.has(th) and g.roll(73)<(.35 if g.rivals[i].kind in ('Spells','Control','Artefakte') else .12):
   g.mana[i]-=3+g.has(th);g.tax();g.enemycast(i);g.enchant[i]=True
 def destroyrock(g,n):
  for j in g.live():
   if g.rivals[j].stage=='Artefakt':return g.finish(j,n)
  if n==A and g.has(KD) and len(g.lib)<=g.buffer()+len(g.humans())+12:
   g.board.remove(g.permanents(KD)[0]);return
  keys=[j for j in g.live() if g.rocks[j] or g.enchant[j]]
  if keys:
   j=max(keys,key=lambda j:(g.rivals[j].notice,g.rocks[j]>0,g.threat(j)))
   if g.rocks[j]:g.rocks[j]-=1;g.removed[j].append(n)
   else:g.enchant[j]=False
   g.once.add('permanent '+n)
 def rescue(g,n,ps):
  for p in ps:
   g.logx['tokens' if p['token'] else 'cards'][n]+=1
   if not p['token'] and (g.iskey(p) if hasattr(g,'iskey') else p['n'] in special):g.logx['key'][n]+=1
 def answer_wipe(g,i,destroy):
  if not g.creatures():return g.wipe(destroy)
  g.protect('destroy' if destroy else 'exile')
  # Preserve stack interaction if a dedicated answer covers the board.
  opts=[sw,fg,den,sink,TP]
  if destroy:opts+=[B,PD,FL,BC,HI]
  def rate(n):
   if n in (PD,B):
    if not g.has(n):return -1000
    kept=[p for p in g.creatures() if p['n']!=n and (n==B or p['human'] or not p['token'] and 'Artifact' in typ(p['n']))]
    missed=sum(2 if p['n'] in special else 1 for p in g.creatures() if p['n']!=n and p not in kept)
    return (6 if n==PD else 5)-5*missed-3*int(n==B and any(r.notice for r in g.rivals)) if kept else -1000
   if n not in g.hand or not g.plan(n):return -1000
   bias={FL:9,BC:6,HI:7,sw:4,fg:4,den:3,sink:2,TP:3}[n]
   return bias+int(n==fg and g.has(cmd))+int(n in [sw,fg,den,sink] and bool(g.has(PD) or g.has(B)))-int(n==TP and g.has(alarm))
  n=max(opts,key=rate)
  if rate(n)<0:return g.wipe(destroy)
  if n in (PD,B):
   g.board.remove(g.permanents(n)[0]);keep=[p for p in g.creatures() if n==B or p['human'] or not p['token'] and 'Artifact' in typ(p['n'])]
   g.rescue(n,keep);ev=g.has(EV);g.board=[p for p in g.board if not p['cre'] or p in keep]
   if ev and not g.has(EV):g.restore()
  else:
   if not g.react([n]):return g.wipe(destroy)
   g.rescue(n,g.creatures())
   if n in [sw,fg,den,sink]:
    if n==sw:g.units[i].append([2,1,False,g.round])
    return
   if n==TP:g.phase(g.board[:]);g.veil=True
  g.units=[[],[],[]];g.chiefs=[False]*3
  for j in g.live():
   if g.rivals[j].stage=='Tapper':g.finish(j,'Wipe')
 def wipe(g,destroy):
  g.units=[[],[],[]];g.chiefs=[False]*3
  ev=g.has(EV);g.board=[p for p in g.board if not p['cre']]
  if ev and destroy:g.restore()
  for j in g.live():
   if g.rivals[j].stage=='Tapper':g.finish(j,'Wipe')
 def guarded(g,u,avail):
  if not any((not u[1] or p['n']=='Birds of Paradise') and g.effective_toughness(p)>u[0] for p in avail):
   g.incomingDamage+=u[0]
   if g.incomingDamage>=g.life:g.logx['survive'][TP if g.veil else TOR]=1
 def incoming(g,d):
  if d>=g.life:g.protect('attack')
  if d>=g.life and g.react([TP]):
   g.phase(g.board[:]);g.veil=True;g.logx['survive'][TP]=1
  else:g.life-=d;g.monarch=False
 def finish(g,i,why):
  r=g.rivals[i]
  if why=='Sieg':
   kind={'Tapper':'damage','Artefakt':'damage','Commander':'damage','Reanimation':'drain','Gratis':'damage','Zauber':'alt','Friedhof':'alt','Faehigkeit':'alt'}[r.line]
   if kind!='alt':
    if not g.veil and not (kind=='damage' and g.ringguard):g.protect(kind)
    if kind=='damage' and g.ringguard:n=TOR
    elif g.veil:n=TP
    elif g.react([TP]):g.phase(g.board[:]);g.veil=True;n=TP
    else:n=None
    if n:
     g.logx['survive'][n]=1;g.once.add('combo '+n);g.logx['delay'][n]+=1
     r.stage='repeat';r.start=g.round+1;return
  super().finish(i,why)
 def attempt(g,i):
  if g.rivals[i].stage=='repeat':return g.finish(i,'Sieg')
  super().attempt(i)
 def results(g):
  g.play()
  assert g.end in ('win','loss_combo','loss_life','loss_draw','draw','open')
  if g.end=='win':assert not g.live()
  if g.end=='loss_combo':assert g.winner>=0
  for x,k in g.engine_draws.items():g.logx['extra'][K if x=='Kutzil' else x]+=k
  for x,k in g.logx['tutor'].items():g.logx['extra'][x]+=k
  for v in g.logx.values():assert set(v)<=set(g.testdeck+[cmd,'Opponent token','@human','@knight','@twotone','@soldier','@warrior']),v
  assert set(g.played)<=set(g.firsthandturn),set(g.played)-set(g.firsthandturn)
  return [g.seed,g.end,g.lastturn,g.firsthandturn,g.played,sorted(g.landuse),sorted(g.once),dict(g.logx),g.mulls,g.tr.export(),g.initial]
def runone(j):
 s=83000000+8*(j//4)+j%4
 return Run(s).results()
if __name__=='__main__':
 with multiprocessing.Pool(4) as workers,open('tracking.jsonl','x') as out:
  for row in workers.imap(runone,range(2000),chunksize=5):out.write(json.dumps(row,ensure_ascii=False)+'\n')
