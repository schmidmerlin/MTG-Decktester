from value import *
combat_spells={ak,BC,stamp,jet,grem,ky,king,'Rising of the Day','Temur Ascendancy',"Samut, Hazoret's Champion",'Lightning Greaves','Finale of Devastation','Forth Eorlingas!',F,KD,ad,"Éowyn, Shieldmaiden",cmd}
class Exchange(Value):
 def skip(g,n,plan,x):
  if super().skip(n,plan,x):return True
  if g.combat_done or g.pre or (n in combat_spells and not (n==cmd and getattr(g,'timing',False))) or (g.haste() and not (n==cmd and getattr(g,'timing',False))) or g.protected:return False
  src,u,rem,_=plan
  # A comparison is only relevant for sources the plan would actually tap.
  if not any(src[i][0] and src[i][0]['cre'] for i in u):return False
  extra=len(rem);cost=benefit=0;commander=False
  for i,out in reversed(list(u.items())):
   p=src[i][0];use=max(0,len(out)-extra);extra=max(0,extra-len(out))
   if not p or not p['cre'] or not use:continue
   d=g.damage_option(p)
   if not d:continue
   if p['n']==cmd and d>=5:commander=True
   cost+=d;benefit+=g.rate(p)*use
  if not cost:return False
  g.stats['decisions']+=1
  if g.turn<4:g.stats['early']+=1
  if commander or cost>benefit:
   g.stats['deferred']+=1;return True
  return False
 def dispatch(g,chosen,options):
  # Apply the same check to optional alternative orders for Kyler.
  if ky in options and iscre(chosen[0]) and not g.combat_done:
   def ok(n):
    if n==chosen[0] or not iscre(n):return True
    q=g.payment(n)
    return not q or not g.skip(n,q,0)
   options=[n for n in options if ok(n)]
  return super().dispatch(chosen,options)
