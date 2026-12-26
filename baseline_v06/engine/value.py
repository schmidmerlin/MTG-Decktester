from balance import *
class Value(Balanced):
 def __init__(g,s,tariff=4.5,deck=main):
  g.tariff=tariff
  super().__init__(s,deck=deck)
 def rate(g,p):
  return 6 if g.turn<4 and p['n']!=cmd else g.tariff
 def damage_option(g,p):
  d=g.strength(p)
  if d<=0:return 0
  if g.protected or g.monarch and g.has(king):return d
  best=0
  for i in g.live():
   blocks=[u[0] for u in g.units[i] if not u[2] and (u[1] or not(g.evasion or p['n']=='Birds of Paradise'))]
   if not blocks or p['n']==F and len(blocks)<2:return d
   if g.stamp or g.jet()>=2 or p['token']=='knight':best=max(best,d-max(blocks))
  return best
 def rank_sources(g,src,n):
  order=super().rank_sources(src,n)
  if g.reacting or g.combat_done or g.opp!=-1:return order
  generic,colors,hybrid=g.cost_for(n)
  cost=max(1,generic+len(colors)+len(hybrid)-len(g.pool))
  for j,(p,opts,r) in enumerate(src):
   if not p or not p['cre']:continue
   power=g.effective_power(p)
   if power<2 and len(opts)==1 and order[j][0]<4:continue
   # Prefer mana at equality. A commander hit gets the exception at five.
   d=g.damage_option(p) if power else 0
   mana=min(cost,max(map(len,opts)))
   expensive=d>g.rate(p)*mana or (p['n']==cmd and d>=5)
   if expensive or p['n']==F and d or (g.vig(p) and d and not g.prefer):
    order[j]=(5,len(opts),d,j)
   elif order[j][0]==5 and not (g.effective_toughness(p)>=3 and any(0<u[0]<g.effective_toughness(p) and not u[1] for i in g.live() for u in g.units[i])):
    order[j]=(3,len(opts),power,j)
  return order
 def useful(g,ids):
  # Allocate only mana actually used by a legal payment plan. A source is counted once per alternative.
  result={}
  for n in g.hand:
   if n in answers:
    if n not in g.relevant:continue
    plan=g.analysis.get(n)
   elif land(n) or g.priority(n)<0 or n in [ak,stamp]:continue
   else:
    x=g.xtarget(n);plan=g.payment(n,x)
    if plan and g.skip(n,plan,x):continue
   if not plan:continue
   src,used,rem,_=plan
   extra=len(rem)
   for j,out in reversed(list(used.items())):
    p=src[j][0];actual=max(0,len(out)-extra);extra=max(0,extra-len(out))
    if p and p['id'] in ids and actual and src[j][2]!='convoke':
     result[p['id']]=max(actual,result.get(p['id'],0))
  return result
 def select_attack(g,a):
  y=super().select_attack(a)
  if g.full or not a or not g.live():return y
  # Keep combat value and protection. Compare damage only where tapping for mana is an alternative.
  candidates={p['id']:p for p,o,r in g.sources(cmd) if p['cre'] and p in a and not g.vig(p)}
  if not candidates:return y
  g.relevant=set(g.wants())
  budget=g.useful(candidates)
  for i,p in candidates.items():
   d=g.damage_option(p)
   if not d:continue
   mana=budget.get(i,0)
   if mana:g.stats['choice']+=1
   if mana and p['n']!=cmd and d<=g.rate(p)*mana:
    if p in y and not (g.has(F) or p['human'] and g.has(KD) or g.forth_cast or g.has(ad) or p['n']==voi):
     y.remove(p);g.stats['held']+=1
   elif p not in y and (p['n']==cmd or mana and d>g.rate(p)*mana):
    # Do not abandon the sole important blocker for chip damage.
    if not any(u[0]>=2 and not u[1] for j in g.live() for u in g.units[j]) or d>5:
     y.append(p);g.stats['attacked']+=1
  return y
