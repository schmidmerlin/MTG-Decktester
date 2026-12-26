"""E36 paired tests of two additional Elves and land substitutions."""
from ramp import *
from collections import Counter

ARBOR='Arbor Elf'
CA='Cavern of Souls';COURT='Secluded Courtyard';ZIG='Ancient Ziggurat'
REF='Reflecting Pool';BRUSH='Brushland';VISTA='Prismatic Vista'
candidate_lands=[CA,COURT,ZIG,REF,BRUSH,VISTA]
cards[ARBOR]=dict(name=ARBOR,mana_cost='{G}',cmc=1,colors=['G'],color_identity=['G'],type_line='Creature — Elf Druid',oracle_text='{T}: Untap target Forest.',power='1',toughness='1')
for n,oracle_text in {
 CA:'Choose Human. Tap: Add C. Tap: Add one mana of any color only to cast a Human creature spell. That spell cannot be countered.',
 COURT:'Choose Human. Tap: Add C. Tap: Add one mana of any color only to cast a Human creature spell or activate a Human creature ability.',
 ZIG:'Tap: Add one mana of any color. Spend only to cast a creature spell.',
 REF:'Tap: Add one mana of any type a land you control could produce.',
 BRUSH:'Tap: Add C. Tap: Add G or W and deal 1 damage to you.',
 VISTA:'Tap, pay 1 life, sacrifice: Search your library for a basic land.'}.items():
 cards[n]=dict(name=n,mana_cost='',cmc=0,colors=[],color_identity=[],type_line='Land',oracle_text=oracle_text)
LANDS.update({CA:'tribal',COURT:'tribal',ZIG:'onlycre',REF:'reflect',BRUSH:'GW',VISTA:'vista'})
FETCH[VISTA]=('Forest','Plains')
ACCEL.add(ARBOR);cheap.add(ARBOR)
assert len(D)==99 and sum(map(landopt,D))==36 and all(n in D for n in (L,TV,EL,EM))
ELF=[FY,ARBOR]
base_s=D[:]
base_e=[{L:FY,TV:ARBOR}.get(n,n) for n in D]
assert len(set(base_e))==99

class LandRamp(Ramp):
 def staticcols(g,n):
  if n in (CA,COURT,ZIG):return set('WURG')
  if n==REF:
   cols=set().union(*(super(LandRamp,g).staticcols(q) for q in g.lib+g.hand if q in LANDS and q!=REF))
   return cols or set('WURG')
  if n==VISTA:return set('GW') if any(q in BASICS for q in g.lib+g.hand) else set()
  return super().staticcols(n)
 def land_options(g,p,forcard=None):
  n=p['n']
  if n in (CA,COURT):return ['C']+(list('WURG') if forcard and iscre(forcard) and human(forcard) else []),'tribal'
  if n==ZIG:return list('WURG') if forcard and iscre(forcard) else [],'creature'
  if n==REF:
   cols=set()
   for q in g.board:
    if q is p or not q['land'] or q['n']==REF:continue
    cols.update(super().land_options(q,forcard)[0])
   return sorted(cols),''
  if n==BRUSH:return ['C','G','W'],''
  return super().land_options(p,forcard)
 def fetch(g,n):
  if n!=VISTA:return super().fetch(n)
  targets=[x for x in g.lib if x in ('Forest','Plains')]
  if not targets:return
  needed=set(c for a in g.hand if not landopt(a) and mv(a)<=g.turn+1 for c in spellcols(a))
  target=max(targets,key=lambda x:(LANDS[x] in needed,x=='Forest'))
  g.lib.remove(target);g.r.shuffle(g.lib);g.playland(target)
 def sources(g,n):
  src=[x for x in super().sources(n) if x[0]['n']!=ARBOR]
  for p in g.permanents(ARBOR):
   if p['tap'] or not g.ready(p):continue
   fs=[q for q in g.board if q['land'] and 'Forest' in typ(q['n'])]
   if not fs:continue
   target=max(fs,key=lambda x:(not x['tap'],len(g.land_options(x,n)[0])))
   bonus=''.join(c for _,c in g.boosts(target))
   opts=[o+bonus for o in g.land_options(target,n)[0]]
   if opts:src.append((p,tuple(opts),'arbor:'+str(target['id'])))
  return src
 def pay(g,plan):
  src,used=plan[:2]
  targets=[int(src[i][2][6:]) for i in used if src[i][2].startswith('arbor:')]
  super().pay(plan)
  for target in targets:
   q=next((p for p in g.board if p['id']==target),None)
   if q:q['tap']=True
   g.diag['arbor_used']=g.diag.get('arbor_used',0)+1

def swapped(d,out,inc):
 assert out in d and inc not in d
 q=[inc if n==out else n for n in d]
 assert len(q)==len(set(q))==99
 return q

N=2160 # 36 land positions x 6 candidates x 10 repetitions
def jobs():
 rng=random.Random(761322)
 combos=[(x,y) for x in base_s if landopt(x) for y in candidate_lands]
 assert len(combos)==216
 for j in range(N):
  x,y=combos[j%len(combos)];s=seed_for(j,109000000)
  yield s,x,y

def work(b):
 s,x,y=b
 result=[]
 for k,d in [('S',base_s),('E',base_e)]:
  for t,deck in [('0',d),('1',swapped(d,x,y))]:
   r=LandRamp(s,k+t,custom=deck).results()
   r[11].update(land_out=x,land_in=y,elves=k=='E',mode='land_randomswap')
   result.append(json.dumps(r,ensure_ascii=False))
 return '\n'.join(result)+'\n'

if __name__=='__main__':
 assert all(len(d)==99 and sum(map(landopt,d))==36 for d in (base_s,base_e))
 print('design',N,len(candidate_lands),flush=True)
 start=time.time()
 with multiprocessing.Pool(8) as workers,gzip.open('../land_randomswap.jsonl.gz','xt',compresslevel=2) as f:
  for j,chunk in enumerate(workers.imap(work,jobs(),chunksize=2),1):
   f.write(chunk)
   if j%360==0:print(j,round(time.time()-start,1),flush=True)
 print('done',j)
