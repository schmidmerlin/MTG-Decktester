from hand import *
ky='Kyler, Sigardian Emissary'
side42=[n for l in Path('slots.txt').read_text().splitlines() for n in l.split('|')[1:]]
assert len(set(main+side42))==146 and len(main)==99 and len(side42)==47
arch='Archivist of Oghma'
cheap={n for n in main+side42 if iscre(n) and mv(n)<=2}
class Final(Weighted):
 def __init__(g,s,f,p,deck=main,policy='new'):
  assert len(deck) in (98,99,108) and cmd not in deck
  g.testdeck=deck;g.policy=policy;g.kytrace=[];g.done=set();g.entries=set();g.usedcards=set()
  super().__init__(s,f,p)
 def hero(g,t,e):
  g.glimpse=False;super().hero(t,e);g.glimpse=False
 def enter_cre(g,p):
  g.entries.add(p['n']);super().enter_cre(p)
 def buffer(g):
  return super().buffer()+10*int('Glimpse of Nature' in g.engine_draws or g.glimpse or g.has('Chulane, Teller of Tales'))+int(g.has(rh) or g.has(arch))*(4+2*max(0,7-g.turn))
 def startenemy(g,i,t):
  super().startenemy(i,t)
  if t<=8 and g.roll(37)<.20 and g.has(arch):
   g.draw(source=arch);g.life+=1;g.stats['search']+=1
 def study(g,i):
  if g.has(rh):
   if g.mana[i] and g.roll(48)<.70:g.mana[i]-=1
   elif len(g.lib)>g.buffer()+4:g.draw(source=rh)
 def enemycast(g,i):
  g.study(i);super().enemycast(i)
 def background(g,i,t):
  before=g.ccost[i]
  super().background(i,t)
  if g.ccost[i]>before:g.study(i)
 def check(g,i,e):
  was=3 in g.used
  super().check(i,e)
  if not was and 3 in g.used and not g.endcheck():g.study(i)
 def priority(g,n):
  if (g.glimpse or g.has('Chulane, Teller of Tales')) and iscre(n) and len(g.lib)<=g.buffer()+10:return -30
  if n=='Glimpse of Nature' and len(g.lib)<g.buffer()+18:return -1
  return super().priority(n)
 def small(g,n):
  return n in cheap and (g.has(I) or g.has(EV) or g.has('Elven Chorus') or (human(n) and g.has(kat)) or n in DORK)
 def projection(g,n,plan):
  # Abort speculative cast after mana accounting. No draw, token or top-card lookahead.
  src,u,rem,_=plan;changed=[];pool=g.pool;board=g.board;nonce=g.nonce;treasure=g.treasure
  try:
   for i in u:
    p=src[i][0]
    if p:
     if src[i][2]=='gold':g.treasure-=1
     else:changed.append((p,p['tap']));p['tap']=True
   g.pool=rem[:];g.board=board[:]
   p=g.addperm(n)
   available=any(v is p for v,o,r in g.sources(ky))
   can=bool(g.payment(ky))
   return available,can
  finally:
   g.pool=pool;g.board=board;g.nonce=nonce;g.treasure=treasure
   for p,t in changed:p['tap']=t
 def dispatch(g,chosen,options):
  n,plan=chosen
  if ky in options and iscre(n) and g.priority(ky)>=0 and g.payment(ky):
   opts=[q for q in options if q!=ky and iscre(q) and g.priority(q)>=0 and g.payment(q)]
   if opts:
    choices=[]
    if g.haste() or g.has(SH):
     for q in opts:
      if g.small(q):
       a,b=g.projection(q,g.payment(q))
       if a:choices.append((not b,mv(q),q))
    count=len(g.creatures())
    threshold=g.policy if isinstance(g.policy,int) else 4
    if count>=threshold:pickname=ky
    elif choices:pickname=min(choices)[2]
    else:pickname=opts[0]
    if g.policy=='old':pickname=n
    if g.policy=='ky':pickname=ky
    g.kytrace.append((g.turn,n,pickname,count,len(choices)))
    if pickname!=n:
     g.planned_x={pickname:0};g.cast(pickname,g.payment(pickname));return
  g.cast(*chosen)
def game(s,f,p,d=main,policy='new'):
 g=Final(s,f,p,d,policy);g.play();return g
def audit(s):
 f=s//4%2;p=s//8%4
 g=game(s,f,p)
 z=game(s,f,p,main,'old') if any(n!=q for t,n,q,k,a in g.kytrace) else g
 h=game(s,f,p,main,'ky') if any(q!=ky for t,n,q,k,a in g.kytrace) else g
 return [s,g.end,z.end,h.end,len(g.kytrace),sum(a>0 and k<4 for t,n,q,k,a in g.kytrace),sum(n!=q for t,n,q,k,a in g.kytrace),g.storm,g.minlib,*[game(s,f,p,main,x).end if any(k==min(4,x) for t,n,q,k,a in g.kytrace) else g.end for x in [3,5]],sum(k<4 for t,n,q,k,a in g.kytrace),sum(k>=4 for t,n,q,k,a in g.kytrace)]
if __name__=='__main__':
 with multiprocessing.Pool(8) as pool,open('Audit.csv','w') as out:
  w=csv.writer(out);w.writerow('seed neu bisher immerKyler optionen haste geaendert storm minlib ab3 ab5 klein gross'.split())
  for r in pool.imap(audit,range(100000,108192),chunksize=8):w.writerow(r)
