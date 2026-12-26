from combat import *
instants={n for n in main+side42 if 'Instant' in typ(n)}
removal=[ER,'Swords to Plowshares','Path to Exile','Chain of Vapor','Get Lost','Generous Gift','Resculpt']
answers=set([HI,DT,TP,sw,CC,LR,GD,FL,BC,sink,fg,den,'Delay']+removal)
class Mana(Battle):
 def __init__(g,s,late=2,scan=True,deck=main):
  g.late=late;g.scan=scan;g.pre=False;g.need=set();g.saved=None;g.analysis={};g.capable=set()
  super().__init__(s,deck=deck)
 def rank_sources(g,src,n):
  # Never float mana between phases. Prefer remaining flexible lands only when they are needed.
  def score(x):
   p,opts,r=x
   return (sum(c in g.need for c in set(''.join(opts))),len(opts))
  ls=[i for i,x in enumerate(src) if x[0] and x[0]['land']]
  already=sum(p['land'] and not p['tap'] and p['id'] in g.held|g.lock for p in g.board)
  last=set(sorted(ls,key=lambda i:score(src[i]),reverse=True)[:max(0,g.late-already)])
  order=[]
  for i,(p,opts,r) in enumerate(src):
   if not p:order.append((0,0));continue
   if g.reacting:rank=1 if p['land'] or not p['cre'] else 2
   elif p['cre']:
    rank=1 if g.prefer or (g.has(I) and iscre(n) and p['n'] not in DORK and not g.has('Elven Chorus') and not (p['human'] and g.has(kat))) else 3
   elif p['land']:rank=4 if i in last else 2
   else:rank=5 if r=='gold' else 2
   order.append((rank,len(opts),g.effective_power(p) if p['cre'] else 0,i))
  return order
 def reserve(g):
  if not g.scan or g.turn<4:return super().reserve()
  g.lock.clear()
 def wants(g):
  cs=g.creatures();alive=g.live();want=[]
  wipe=getattr(g,"control",1) in alive and 1 not in g.used and len(cs)>=3 and g.lands[getattr(g,"control",1)]>=3
  combo=any(g.lands[j]>=3 for j in alive)
  spot=bool(alive) and 0 not in g.used and any(p['n'] in (cmd,kat,her,ky,grem,I,Q,S,F,jet) and not g.shroud(p) for p in cs)
  if combo or wipe:want.extend([fg,sw,den,'Delay'])
  if combo:want.append(sink)
  if wipe:want.extend([CC,FL,BC,HI,DT,TP,sink])
  if spot:want.extend([LR,GD,HI,DT,TP,sw,fg,den,'Delay'])
  if any(g.units[i] for i in alive) and (g.life<=12 or any(u[0]>=4 for i in alive for u in g.units[i])):want.extend(removal)
  if getattr(g,"control",1) in alive and 2 not in g.used and g.lands[getattr(g,"control",1)]>=2:want.extend([fg,sw,den,'Delay'])
  return list(dict.fromkeys(n for n in want if n in g.hand))
 def safeguard(g):
  if not g.scan or g.turn<4:return super().safeguard()
  g.reserve_hand()
 def reserve_hand(g):
  g.held=set();g.lock.clear();g.saved=None
  want=g.wants()
  g.need={c for n in want for c in mv_cost(n) if c in 'WURG'}
  if g.pre:
   # Direct, legal taps for an unrestricted spell, checked separately from convoke.
   g.capable={p['id'] for p,o,r in g.sources(sw) if p['cre'] and o}
   g.analysis={n:g.plan(n) for n in g.hand if n in instants}
   g.stats['scans']+=1
   g.stats['dorkWindows']+=bool(g.capable)
  for n in want:
   plan=g.analysis[n] if g.pre else g.plan(n)
   if not plan:continue
   src,u=plan[:2]
   if not u:continue
   g.saved=n
   g.held={src[i][0]['id'] for i in u}
   g.lock=g.held.copy()
   if n==CC:g.stats['reserveCC']+=1
   if g.pre:
    g.stats['preHeld']+=1
    g.stats['viaCreature']+=bool(g.capable & g.held)
   break
 def select_attack(g,a):
  # Battle selects on empty hands too. Explicitly scan even with no attackers.
  g.pre=True
  try:
   if not a or not g.live():g.safeguard()
   return super().select_attack(a)
  finally:g.pre=False
 def combat(g):
  super().combat()
  if g.scan and g.saved and g.saved in g.hand:
   g.stats['postReady']+=bool(g.plan(g.saved))
 def hero(g,t,e):
  g.need=set();g.saved=None
  super().hero(t,e)
  if t<4 or g.endcheck():return
  g.stats['turns']+=1
  g.stats['lands']+=sum(p['land'] and not p['tap'] for p in g.board)
  want=g.wants()
  if want:
   g.stats['useful']+=1
   g.stats['ready']+=any(g.plan(n) for n in want)
 def react(g,ch):
  result=super().react(ch)
  if result in answers:g.stats['responses']+=1
  return result
