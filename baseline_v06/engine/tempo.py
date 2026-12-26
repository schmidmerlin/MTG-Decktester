from curve import *
class Tempo(Curve):
 def __init__(g,s,t4=4,guard4=True,deck=main):
  assert type(t4)==int and 3<=t4<=6
  g.t4rate=t4;g.guard4=guard4;g.lanes={}
  super().__init__(s,deck=deck)
 def rate(g,p):
  if g.turn<=3:return 6
  if g.turn==4:return g.t4rate
  return 3 if g.turn<=6 else 2
 def select_attack(g,a):
  g.lanes={}
  y=super().select_attack(a)
  if not g.guard4 or g.turn>4 or not y:return y
  # Do not rely on another attacker drawing a block. Preserve even a token with no engine.
  g.unblock=g.monarch and any(q['n']==king for q in y)
  if g.has(ad) and any(any(not u[2] and u[0]>=1 for u in g.units[i]) for i in g.live()) and not(g.unblock or g.protected or g.evasion and all(not any(u[1] and not u[2] for u in g.units[i]) for i in g.live())):
   g.stats['avoidAdeline']+=1;g.full=False;return []
  kept=[]
  for p in y:
   lanes=[j for j in g.live() if not g.risk(p,j)]
   if p['n']==voi:lanes=[j for j in lanes if not g.blockers(j,p)]
   if not lanes:
    g.stats['avoidAttackToken' if p['token'] else 'avoidAttackCard']+=1;continue
   g.lanes[p['id']]=lanes;kept.append(p)
  if g.full and not g.lethal(g.focus,[p for p in kept if g.focus in g.lanes[p['id']]]):g.full=False
  return kept
 def assign(g,p,live,hp,cd,groups):
  i=super().assign(p,live,hp,cd,groups)
  if not g.guard4 or g.turn>4:return i
  if p['id'] in g.lanes:lanes=g.lanes[p['id']]
  elif p.get('temp'):lanes=[j for j in g.live() if not g.blockers(j,p)]
  else:return i
  if i in lanes or not lanes:return i
  return max(lanes,key=lambda j:(j in live,not g.blockers(j,p),g.threat(j)))
 def check(g,i,e):
  if g.round>4:return super().check(i,e)
  before={p['id']:p for p in g.creatures()}
  super().check(i,e)
  for p in g.creatures()+g.phased:before.pop(p['id'],None)
  for p in before.values():g.stats['checkToken' if p['token'] else 'checkCard']+=1
 def play(g):
  r=super().play()
  if g.guard4:assert sum(g.stats[k] for k in early)==0,(g.seed,g.stats)
  return r
early=['early'+a+b for a in ('Attack','Block') for b in ('Token','Card')]
