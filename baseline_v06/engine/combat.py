from final import *
class Battle(Final):
 def __init__(g,s,smart=True,cross=True,deck=main):
  g.smart=smart;g.cross=cross;g.held=set();g.focus=None;g.big=False;g.full=False
  super().__init__(s,s//4%2,s//8%4,deck)
 def sources(g,n):
  src=super().sources(n)
  if n==CC:
   # One entry per body, with a choice of using mana or convoking, never both.
   rest=[x for x in src if not x[0]['cre']]
   byid={p['id']:opts for p,opts,r in src if p['cre']}
   for p in g.creatures():
    if p['tap']:continue
    white=p['token'] in ('human','twotone') if p['token'] else 'W' in spellcols(p['n'])
    opts=tuple(dict.fromkeys(('W' if white else 'C',)+byid.get(p['id'],())))
    rest.append((p,opts,'convoke'))
   return rest
  if not g.reacting and g.held:src=[z for z in src if z[0]['id'] not in g.held]
  return src
 def plan(g,n):
  old=g.reacting;pool=g.pool
  try:
   g.reacting=True;g.pool=[]
   return g.payment(n)
  finally:g.reacting=old;g.pool=pool
 def safeguard(g):
  g.held=set()
  if not g.smart:return
  cs=g.creatures()
  if not cs:return
  want=[]
  if 1 not in g.used and g.hp[getattr(g,"control",1)]>0 and g.turn>=3 and len(cs)>=3:
   want.extend([sw,CC,BC])
  if 0 not in g.used and bool(g.live()) and any(p['n'] in (cmd,kat,her,ky,grem,I,Q,S,F,jet) and not g.shroud(p) for p in cs):want.extend([LR,GD,sw])
  for n in want:
   if n not in g.hand:continue
   plan=g.plan(n)
   if plan:
    src,u=plan[:2];g.held={src[i][0]['id'] for i in u}
    if n==CC:g.stats['reserveCC']+=1
    break
 def mainphase(g):
  g.safeguard();super().mainphase()
 def hero(g,t,e):
  g.held=set();super().hero(t,e)
  if CC in g.hand and 1 not in g.used and g.hp[getattr(g,"control",1)]>0 and len(g.creatures())>=3:
   g.stats['ccWindows']+=1
   if g.plan(CC):g.stats['ccReady']+=1
 def threat(g,i):
  # Only observed resources, identities of scenario seats and spent events.
  return sum(u[0] for u in g.units[i])+g.rocks[i]*2+((18 if g.lands[i]>=3 else 6) if i==2 and 3 not in g.used else 0)+(11 if i==1 and 1 not in g.used and g.lands[i]>=3 else 0)
 def damage(g,d,commander=False):
  if not g.smart:return super().damage(d,commander)
  if g.live():g.hp[max(g.live(),key=lambda i:(g.hp[i]<=d,g.threat(i),-g.hp[i]))]-=d
 def vig(g,p):
  return p.get('vigilance') or g.jet()>=1 or g.has(I) or p['human'] and g.has(grem) or not p['token'] and 'Vigilance' in oracle(p['n'])
 def blockers(g,i,p):
  if g.protected or g.unblock:return []
  return [u for u in g.units[i] if not u[2] and (u[1] or not (g.evasion or p['n']=='Birds of Paradise'))]
 def strength(g,p):
  return g.effective_power(p)*(2 if p.get('double') or g.jet()==3 else 1)
 def lethal(g,i,a):
  # Estimate against visible blockers, without reading the event of the round.
  total=0;spent=set()
  for p in sorted(a,key=g.strength,reverse=True):
   d=g.strength(p);b=[u for u in g.blockers(i,p) if id(u) not in spent]
   if b and not (p['n']==F and len(b)<2):
    u=max(b,key=lambda v:v[0]);spent.add(id(u))
    d=max(0,d-u[0]) if g.jet()>=2 or g.stamp or p['token']=='knight' else 0
   total+=d
   if p['n']==cmd and not g.infect and g.cd[i]+d>=21:return True
  return total>=g.combat_hp()[i]
 def select_attack(g,a):
  g.focus=None;g.big=False;g.full=False;g.unblock=False;g.covered=set()
  if not a or not g.live():return a
  g.stats['available']+=len(a)
  g.stats['small']+=int(len(a)<=2)
  if not g.smart:return a
  g.safeguard()
  g.unblock=g.monarch and any(p['n']==king for p in a)
  danger=sorted(g.live(),key=lambda i:(g.threat(i),-g.hp[i]),reverse=True)
  kills=[i for i in danger if g.lethal(i,a)]
  g.focus=kills[0] if kills else danger[0]
  g.big=bool(g.protected or g.evasion or g.stamp or g.jet()>=2 or any(p.get('double') for p in a) or sum(p['buff']>=3 for p in a)>=2)
  if kills:
   g.full=True;g.stats['killAttempt']+=1
   g.stats['topAttempt']+=int(g.focus==danger[0])
   return a
  keep=g.held|g.lock
  y=[];face=g.has(F);draw=g.has(KD);mana={p['id'] for p,o,r in g.sources(cmd) if p['cre']}
  for p in a:
   vig=g.vig(p);d=g.strength(p)
   if not vig and p['id'] in keep:
    g.stats['heldForAnswer']+=1;continue
   safe=any(not any(u[0]>=g.effective_toughness(p) for u in g.blockers(i,p)) or p['n']==F and len(g.blockers(i,p))<2 for i in danger)
   value=(g.has("Kutzil, Malamet Exemplar") and g.effective_power(p)>p["p"] or face or draw and p['human'] or g.forth_cast or p['n']==king or g.has(ad) or p['n']==voi)
   if g.big or g.unblock or (safe and (vig or value or d>=5 or len(a)>=3 and p['id'] not in mana)):y.append(p)
  if not g.big and not g.unblock:
   # Retain one useful defender when it can deter incoming damage.
   threats=[u[0] for i in danger for u in g.units[i] if not u[1]]
   if threats and len(y)<=3 and not any(not p['tap'] and (p not in y or g.vig(p)) and g.effective_toughness(p)>min(threats) for p in g.creatures()):
    opts=[p for p in y if not g.vig(p) and g.effective_toughness(p)>min(threats) and g.strength(p)<=5]
    if opts and not (face and len(y)==1):y.remove(max(opts,key=g.effective_toughness))
  if g.big:g.stats['buffAttack']+=int(bool(y))
  if len(a)<=2 and not y:g.stats['smallPass']+=1
  if g.has('Reconnaissance') and getattr(g,'recon_enabled',True):
   extend=getattr(g,'recon_extra_attackers',None)
   if extend:y=extend(a,y)
  return y
 def assign(g,p,live,hp,cd,groups):
  if 'defender' in p:return p['defender']
  if not g.smart:return (live or g.live())[-1]
  targets=live or g.live()
  if g.full:
   # Damage allocated to blocked creatures cannot be spent again.
   for i in sorted(g.live(),key=lambda x:(x==g.focus,g.threat(x)),reverse=True):
    if i in g.covered:continue
    if not groups[i] or not g.lethal(i,[q for q,d in groups[i]]):return i
    g.covered.add(i)
  def rank(i):
   b=g.blockers(i,p);openlane=not b or p['n']==F and len(b)<2
   return (openlane, g.has(F) and not groups[i],g.threat(i),-hp[i])
  return max(targets,key=rank)
 def combat(g):
  before=set(g.live());super().combat()
  g.stats['attackers']+=g.numattack
  if g.full and g.focus in before and g.hp[g.focus]<=0:g.stats['targetKilled']+=1
  if len(g.hit)>=2:g.stats['multi']+=1
 def divert(g,i,j,u,avail):
  if not g.cross or u[0]>3 or g.life<=u[0]:return False
  targets=[k for k in g.live() if k!=i and not any(not v[2] and (not u[1] or v[1]) for v in g.units[k])]
  if not targets:return False
  strong=any((not u[1] or p['n']=='Birds of Paradise') and g.effective_toughness(p)>u[0] and g.effective_power(p)>=u[0] for p in avail)
  if random.Random(10000000*g.seed+10000*g.round+100*i+j).random()>=(.65 if strong else .12):return False
  k=min(targets,key=lambda x:(g.hp[x],x));u[2]=True;g.hp[k]-=u[0]
  g.stats['cross']+=1;g.stats['crossDamage']+=u[0];g.stats['deter']+=strong
  if g.hp[k]<=0:g.units[k]=[]
  return True
