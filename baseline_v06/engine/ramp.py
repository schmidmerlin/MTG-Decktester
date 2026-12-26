from analyse import *
import categories
D=[l[2:] for l in Path('../Aragorn_V1_D.txt').read_text().splitlines() if l]
assert D.pop()==cmd and len(D)==99
L="Nature's Lore";TV='Three Visits';AS='Arcane Signet';FS='Farseek';FW='Fellwar Stone';CM='Chrome Mox';MD='Mox Diamond';FY='Fyndhorn Elves';WG='Wild Growth';US='Utopia Sprawl';GG='Gilded Goose'
old=["Avacyn's Pilgrim",'Birds of Paradise',NH,'Delighted Halfling',sol,AS,L,TV]
new=[EL,EM,FY,GG,WG,US,FS,FW,CM,MD]
for n in [GG,WG,US]:
 cards[n]=dict(name=n,mana_cost='{G}',cmc=1,colors=['G'],color_identity=['G'],type_line='Creature — Bird' if n==GG else 'Enchantment — Aura',power=0,toughness=2,oracle_text='Flying' if n==GG else '')
categories.mana.update(old+new)
DORK.update({FY:'G',GG:'WURG'});ACCEL.update(new);cheap.update([FY,GG])
class Ramp(Base):
 def __init__(g,*a,**kw):
  g.food=0;g.auras={}
  super().__init__(*a,**kw)
  g.fell={i:random.Random(g.seed*578+i).sample(list('WURG'),2) for i in range(3)}
 def legal(g,n):
  return [p for p in g.board if p['land'] and p['n'] not in (CRAD,CITY,'Paths of the Dead','Plaza of Heroes','Henneth Annûn') and (n==WG or 'Forest' in typ(p['n']))]
 def priority(g,n):
  if n in [WG,US]:
   if not g.legal(n):return -50
   return 9 if g.turn<=3 else 4
  if n in (EL,EM,FY,GG):return 10 if g.turn<=3 else 5
  if n==MD and not any(land(x) for x in g.hand):return -50
  if n==CM and not any(x!=n and not landopt(x) and 'Artifact' not in typ(x) and spellcols(x) for x in g.hand):return -50
  return super().priority(n)
 def enter_cre(g,p):
  super().enter_cre(p)
  if p['n']==GG:g.food+=1
 def resolve(g,n):
  super().resolve(n)
  if n in (US,WG) and g.has(n):
   ls=g.legal(n)
   if not ls:g.board.remove(g.permanents(n)[0]);return
   p=max(ls,key=lambda p:(not p['tap'],p['n'] in BASICS))
   existing=set().union(*(g.staticcols(x['n']) for x in g.board if x['land']))
   c='G' if n==WG else max('WURG',key=lambda c:(c not in existing,sum(c in spellcols(x) for x in g.hand if not landopt(x))))
   g.auras[n]=(p['id'],c)
 def boosts(g,p):return [(n,c) for n,(i,c) in g.auras.items() if i==p['id'] and g.has(n)]
 def sources(g,n):
  src=super().sources(n)
  if not g.auras and not g.has(FW) and not g.has(GG):return src
  z=[]
  for p,o,r in src:
   if p['n']==GG and not g.food and not (g.has(EV) or g.has(I) and iscre(n)):continue
   if p['n']==FW:
    cols={c for i in g.live() if g.lands[i] for c in g.fell[i]}
    o=tuple(x for x in o if x[0] in cols)
    if not o:continue
   if p['land'] and g.auras:
    s=''.join(c for _,c in g.boosts(p));o=tuple(x+s for x in o)
   z.append((p,o,r))
  return z
 def factors(g,p,out):
  if p['land'] and g.auras:
   bonus=g.boosts(p)
   if bonus:return super().factors(p,out[:-len(bonus)])+[Counter({x:1}) for x,c in bonus]
  if p['n']==GG and (g.has(EV) or g.has(I) and g.lastSpell and iscre(g.lastSpell)):
   return [split([EV] if g.has(EV) else [I])]+([split([KIN])] if len(out)>1 else [])
  return super().factors(p,out)
 def pay(g,plan):
  for i in plan[1]:
   p=plan[0][i][0]
   if p and p['n']==GG and not(g.has(EV) or g.has(I) and g.lastSpell and iscre(g.lastSpell)):g.food=max(0,g.food-1)
  super().pay(plan)
 def hero(g,t,e):
  super().hero(t,e)
  if t<=4:
   g.diag['lands'+str(t)]=sum(p['land'] for p in g.board)
   g.diag['hand'+str(t)]=sum(not landopt(x) for x in g.hand)
 def results(g):
  r=super().results()
  assert len(g.testdeck)==99
  return r
def one(job):
 s,k,d,out=job
 try:
  z=Ramp(s,k,custom=d[:]).results();z[11]['out']=out
  return json.dumps(z,ensure_ascii=False)
 except Exception:print('FAILED',s,k,out,flush=True);raise
def stream(mode,n,base):
 if mode!='screen':lists=json.load(open('../'+mode+'.json'))
 for j in range(n):
  s=seed_for(j,base)
  if mode=='screen':
   ix=random.Random(561+j//99).sample(range(99),99)[j%99]
   yield s,'D',D,''
   for c in new+['Forest','Plains','Lush Portico',INS,ch]:
    d=D.copy();d[ix]=c;yield s,c,d,D[ix]
   for c in [L,TV,AS,sol]:
    alt=[INS,ch,cop,'Get Lost'][j%4]
    yield s,'minus '+c,[alt if x==c else x for x in D],c
  else:
   for k,d in lists.items():
    assert len(d)==99 and all(v==1 or x in BASICS for x,v in Counter(d).items())
    yield s,k,d,''
def run(mode,n,base):
 start=time.time()
 with multiprocessing.Pool(8) as mp,gzip.open('../'+mode+'.jsonl.gz','xt',compresslevel=3) as f:
  for j,line in enumerate(mp.imap(one,stream(mode,n,base),chunksize=6),1):
   f.write(line+'\n')
   if j%2000==0:print(mode,j,round(time.time()-start,1),flush=True)
 print(mode,j,'done')
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
