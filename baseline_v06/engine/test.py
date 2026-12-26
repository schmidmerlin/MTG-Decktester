from swaps import *
rocks=['Arcane Signet','Fellwar Stone',sol,'Chrome Mox','Mox Diamond','Springleaf Drum']
variants=[('V0',[]),('frei',[])]+[(a+' für '+b,[(a,b)]) for a in rocks[2:] for b in ['Minas Tirith','Lush Portico','Dol Amroth']]+[(a+' für '+b,[(a,b)]) for a in lands for b in rocks[:2]]+[('beide Duals',list(zip(lands,rocks))),('Cradle für Signet',[("Gaea's Cradle",rocks[0])]),('Cradle für Fellwar',[("Gaea's Cradle",rocks[1])])]
cre=[n for n in main if iscre(n)]
assert len(cre)==33
class Pilot(Test):
 def __init__(g,deck,v,*args):
  g.drawns=set();g.lock=set();g.reacting=False;g.v=v;g.reserve_count=0;g.answers=0;g.treasure=0;g.payments=0;g.mdfcl=set();g.early=set()
  super().__init__(deck,'',*args)
 def first(g,p):return p['n'] in ('Éowyn, Shieldmaiden',th,'Thalia, Heretic Cathar')
 def connect(g,i,p):
  if g.has('Professional Face-Breaker') and i not in g.hit:
   g.treasure+=1;g.hit.add(i)
 def attacking(g,a):
  if len(a)==1 and g.has('Noble Hierarch'):a[0]['buff']+=1
  if a:
   high=max(g.effective_power(p) for p in a)
   for p in a:
    if (p['token']=='twotone' or p['n']=='Torens, Fist of the Angels') and g.effective_power(p)<high:p['counters']+=1
  super().attacking(a)
 def hero(g,t,e):
  g.lock.clear()
  super().hero(t,e)
  if t==3:g.early=g.drawns.copy()
  g.lock.clear()
 def reserve(g):
  if g.v==1 or g.turn<3:return
  want=[]
  if (3 not in g.used and bool(g.live()) and g.turn>=4) or (getattr(g,"control",1) in g.live() and (2 not in g.used or 1 not in g.used)):want.append(sw)
  if g.turn>=5 and bool(g.live()) and 3 not in g.used:want.append(sink)
  if 0 not in g.used and any(g.has(n) for n in [cmd,kat,her,grem,'Kyler, Sigardian Emissary']):want+=["Legolas's Quick Reflexes","Galadriel's Dismissal"]
  if g.life<=18 or any(any(u[0]>=4 for u in g.units[i]) for i in g.live()):want+=['Swords to Plowshares','Path to Exile']
  for n in want:
   if n not in g.hand:continue
   plan=g.payment(n)
   if not plan:continue
   src,u=plan[:2]
   if any(not src[i][0] or src[i][0]['cre'] or src[i][2]=='drum' for i in u):continue
   if len(u)>1 and g.turn<5:continue
   if not g.has(cmd) and g.payment(cmd) and g.turn<=4 and n!=sw:continue
   g.lock={src[i][0]['id'] for i in u};g.reserve_count+=1;return
 def sources(g,n):
  src=super().sources(n)
  if g.lock and not g.reacting:src=[a for a in src if a[0]['id'] not in g.lock]
  if g.treasure:src.extend([({'id':-i-1,'n':'Treasure','cre':False,'tap':False,'land':False},tuple('WURG'),'gold') for i in range(g.treasure)])
  return src
 def pay(g,plan):
  for i in plan[1]:
   a=plan[0][i]
   if a[2]=='gold':g.treasure-=1
   if a[0] and a[0]['id'] in g.lock:g.payments+=1
  super().pay(plan)
 def payment(g,n,x=0):
  plan=super().payment(n,x)
  if plan and any(plan[0][i][2]=='drum' for i in plan[1]):
   ids={plan[0][i][0]['id'] for i in plan[1] if plan[0][i][0]}
   if not any(not p['tap'] and p['id'] not in ids for p in g.creatures()):return None
  return plan
 def react(g,choices):
  g.reacting=True
  try:
   a=super().react(choices)
   if a:g.answers+=1
   return a
  finally:g.reacting=False
 def playland(g,n):
  if n in MDFC:g.mdfcl.add(n)
  super().playland(n)
 def priority(g,n):
  if n=='Chrome Mox' and not any(x!=n and not landopt(x) and 'Artifact' not in typ(x) and spellcols(x) for x in g.hand):return -10
  return super().priority(n)
 def extra_actions(g):
  if g.combat_done and len(g.hand)<4 and len(g.lib)>14:
   for p in g.permanents('Loran of the Third Path'):
    if not p['tap'] and g.ready(p):p['tap']=True;g.draw(source=p['n']);return True
  return super().extra_actions()
def mask(names):return sum(1<<j for j,n in enumerate(cre) if n in names)
def run(job):
 v,start=job;deck=main[:]
 for a,b in variants[v][1]:deck[deck.index(b)]=a
 assert len(set(deck))==99
 rows=[]
 for s in range(start,start+8):
  for f in range(2):
   for p in range(4):
    g=Pilot(deck,v,s,f,p,s%4);r=g.play()
    rows.append([v,s,r[1],r[2],g.end,r[5],g.mulls,g.commander_turn or 0,g.storm,g.reserve_count,g.answers,g.payments,len(g.mdfcl),mask(g.initial),mask(g.drawns),mask(set(n for t,n in g.cast_log)),mask(g.tutored),mask(g.early),mask(g.mdfcl),int(any(n in rocks for t,n in g.cast_log)),sum(landopt(n) for n in g.initial)])
 return rows
if __name__=='__main__':
 small=int(sys.argv[1]);big=int(sys.argv[2])
 jobs=[(v,s) for v in range(len(variants)) for s in range(31000,31000+(big if v==0 else small),8)]
 with multiprocessing.Pool(8) as pool,open('Partien.csv','w') as out:
  w=csv.writer(out);w.writerow('v seed field profile result turn mulls cmd peak reserve answers paid mdfc keep draw cast tutor early landmode rock landoptions'.split())
  for rs in pool.imap(run,jobs):w.writerows(rs)
