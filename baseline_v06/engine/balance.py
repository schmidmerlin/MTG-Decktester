from pilot import *
class Balanced(PilotMana):
 def rank_sources(g,src,n):
  order=super().rank_sources(src,n)
  if g.reacting:return order
  for i,(p,o,r) in enumerate(src):
   if not p or not p['cre'] or order[i][0]!=3:continue
   important=(p['n']==cmd or p['n']==F or g.effective_power(p)>=4 or p.get('double') or
     g.effective_toughness(p)>=3 and any(0<u[0]<g.effective_toughness(p) and not u[1] for j in g.live() for u in g.units[j]))
   if important:order[i]=(5,*order[i][1:])
  return order
