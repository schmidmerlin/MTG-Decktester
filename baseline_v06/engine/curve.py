from priority import *
stax={D,V,H,th,P,DEN}
engines={kat,her,I,F,ky,cmd,Q,S,'Bloom Tender','Captain Sisay',jet}
class Curve(Priority):
 def __init__(g,s,fall=True,retain=True,excess=True,deck=main,floor=2.5,timing=None):
  g.timing=fall if timing is None else timing
  g.fall=fall;g.retain=retain;g.excess=excess;g.floor=floor;g.budget={}
  super().__init__(s,deck=deck)
 def rate(g,p):
  if not g.fall or g.turn<4:return super().rate(p)
  return (6+g.floor)/2 if g.turn==4 else g.floor
 def useful(g,ids):
  g.read_only=True
  try:g.budget=super().useful(ids)
  finally:g.read_only=False
  return g.budget
 def skip(g,n,plan,x):
  if g.timing and getattr(g,'read_only',False):
   return n in (MA,KD) and score(g.hand,n)>2
  return super().skip(n,plan,x)
 def risk(g,p,i,blockers=None):
  if g.protected or g.unblock:return False
  b=g.blockers(i,p) if blockers is None else blockers
  if p['n']==F and len(b)<2:return False
  if not b:return False
  high=max(u[0] for u in b)
  return high>=g.effective_toughness(p) and not ((g.first(p) or p.get('double') or g.jet()==3) and g.effective_power(p)>=high)
 def assign(g,p,live,hp,cd,groups):
  i=super().assign(p,live,hp,cd,groups)
  if not g.retain or g.full or 'defender' in p or not g.risk(p,i):return i
  safe=[j for j in live if not g.risk(p,j)]
  return max(safe,key=g.threat) if safe else i
 def forecast(g,a):
  hp=g.combat_hp();cd=g.combat_cd();groups=[[],[],[]];g.covered=set()
  for p in sorted(a,key=lambda p:(p['n']==cmd,g.effective_power(p)),reverse=True):
   live=[j for j in g.live() if hp[j]>0 and cd[j]<21]
   i=g.assign(p,live,hp,cd,groups);d=g.strength(p)
   hp[i]-=d;groups[i].append((p,d))
   if p['n']==cmd:cd[i]+=d
  g.covered=set()
  kills=set();loss=[]
  for i in g.live():
   units=[u for u in g.units[i] if not u[2] and not g.unblock and not g.protected]
   if units and any(p['n']==king for p in a):units.pop()
   hits=0;leader=g.combat_cd()[i]
   for p,d in groups[i]:
    b=[u for u in units if u[1] or not (g.evasion or p['n']=='Birds of Paradise')]
    if b and not (p['n']==F and len(b)<2):
     u=max(b,key=lambda u:u[0])
     if u[0]>=g.effective_toughness(p) or hp[i]<=0 or cd[i]>=21 or d>=5:
      if g.risk(p,i,b):loss.append(p)
      units.remove(u)
      d=max(0,d-u[0]) if p['token']=='knight' or g.jet()>=2 or g.stamp else 0
    hits+=d
    if p['n']==cmd:leader+=d
   if hits>=g.combat_hp()[i] or (not g.infect and leader>=21):kills.add(i)
  return kills,loss
 def surplus(g,a,y):
  if not g.excess or g.turn<4 or g.life<=8:return
  free=[p for p,o,r in g.sources(cmd) if p['cre'] and p in a and p not in y and p['id'] not in g.budget]
  if not free:return
  # Only surplus after the first main phase and the protection reserve.
  if not g.has(cmd) and g.payment(cmd):return
  if any(n not in answers and not land(n) and g.priority(n)>=0 and g.payment(n,g.xtarget(n)) for n in g.hand):return
  for p in free:
   if p['id'] in g.held|g.lock or g.damage_option(p)<(3 if g.turn==4 else 2):continue
   if not any(not g.blockers(j,p) for j in g.live()):continue
   if not g.vig(p) and any(g.units[j] for j in g.live()) and not any(q!=p and not q['tap'] and (q not in y or g.vig(q)) and g.effective_toughness(q)>=3 for q in g.creatures()):continue
   y.append(p);g.stats['extra']+=1
 def select_attack(g,a):
  g.budget={}
  y=super().select_attack(a)
  if not a or not g.live():return y
  if not g.full:g.surplus(a,y)
  if not g.retain or not y or g.protected or g.unblock:return y
  if not any(any(not u[2] for u in g.units[i]) for i in g.live()):return y
  # Keep an achievable elimination, otherwise inspect the marginal damage lost by withdrawing a body.
  kills,loss=g.forecast(y)
  if len(kills)==len(g.live()):return y
  for p in sorted([q for q in loss if not q['token']],key=lambda q:(q['n'] in stax,q['n'] in engines,mv(q['n'])),reverse=True):
   if p not in loss:continue
   reduced=[q for q in y if q is not p]
   newkills,newloss=g.forecast(reduced)
   if not kills.issubset(newkills):continue
   # A late trade is acceptable for ordinary creatures, not automatically for engines.
   if p['n'] not in stax|engines and g.turn>=5 and (g.damage_option(p)>=g.rate(p)*mv(p['n']) or g.has(KD) and p['human']):continue
   if any(q not in loss and q['n'] in stax|engines for q in newloss):continue
   y=reduced;kills,loss=newkills,newloss
   g.stats['save']+=1;g.stats['saveStax']+=int(p['n'] in stax)
  return y
 def combat(g):
  before={p['id']:p for p in g.creatures() if not p['token']}
  super().combat()
  for p in g.creatures():before.pop(p['id'],None)
  g.stats['dead']+=len(before);g.stats['deadStax']+=sum(p['n'] in stax for p in before.values())
