from exchange import *
class Priority(Exchange):
 def skip(g,n,plan,x):
  if not g.combat_done and not g.pre and (n not in combat_spells or n==cmd and getattr(g,'timing',False)):
   src,used=plan[:2]
   taps={src[i][0]['id'] for i in used if src[i][0] and src[i][0]['cre']}
   if taps:
    a=[p for p in g.creatures() if not p['tap'] and (g.ready(p) or p.get('haste')) and g.effective_power(p)>0]
    keep=[p for p in a if p['id'] not in taps]
    old=getattr(g,'unblock',False)
    try:
     for j in g.live():
      if sum(g.strength(p) for p in a)<g.hp[j] and not any(p['n']==cmd and g.cd[j]+g.strength(p)>=21 for p in a):continue
      g.unblock=g.monarch and any(p['n']==king for p in a)
      if not g.lethal(j,a):continue
      g.unblock=g.monarch and any(p['n']==king for p in keep)
      if not g.lethal(j,keep):
       g.stats['lethal']+=1;return True
    finally:g.unblock=old
    if any(p['id'] in taps and g.vig(p) and g.damage_option(p)>0 and not g.has(I) for p in a) and n not in (kat,her,'Elven Chorus',I,'Bloom Tender'):
     g.stats['vig']+=1;return True
  return super().skip(n,plan,x)
