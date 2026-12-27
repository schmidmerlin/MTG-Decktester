"""F36 B4 full ramp replacement tests, including zero-sum Game Changer costs."""
from arbor_alternativen import *
from ramp_pool import SKY,DRUM
from collections import Counter
import categories

F=[x[2:] for x in Path('../Aragorn_F36.txt').read_text().splitlines() if x.startswith('1 ')]
assert F.pop()==cmd and len(F)==len(set(F))==99 and sum(map(landopt,F))==36
PRIEST='Priest of Titania';CHORUS='Elven Chorus';PETAL='Lotus Petal'
TOMB='Ancient Tomb';CAV='Gemstone Caverns';SANCTUM="Serra's Sanctum";WORKSHOP="Mishra's Workshop"
VAULT='Mana Vault';GRIM='Grim Monolith';AMBER='Mox Amber';OPAL='Mox Opal'

def addcard(n,cost,cmc,co,ty,oracle_text,power=None,toughness=None):
 cards[n]=dict(name=n,mana_cost=cost,cmc=cmc,colors=list(co),color_identity=list(co),type_line=ty,oracle_text=oracle_text,power=power,toughness=toughness)

addcard(PRIEST,'{1}{G}',2,'G','Creature — Elf Druid','{T}: Add {G} for each Elf on the battlefield.','1','1')
addcard(PETAL,'{0}',0,'','Artifact','{T}, Sacrifice this artifact: Add one mana of any color.')
addcard(GRIM,'{2}',2,'','Artifact','{T}: Add {C}{C}{C}. This artifact does not untap during your untap step. {4}: Untap this artifact.')
for n,ty,oracle_text in [
 (TOMB,'Land','{T}: Add {C}{C}. This land deals 2 damage to you.'),
 (CAV,'Legendary Land','Opening hand on draw: exile a card, begin with this land and a luck counter. {T}: Add {C} or one mana of any color if lucky.'),
 (SANCTUM,'Legendary Land','{T}: Add {W} for each enchantment you control.'),
 (WORKSHOP,'Land','{T}: Add {C}{C}{C}. Spend this mana only to cast artifact spells.')]:
 addcard(n,'',0,'',ty,oracle_text)

LANDS.update({TOMB:'CC',CAV:'caverns',SANCTUM:'sanctum',WORKSHOP:'workshop'})
DORK.update({PRIEST:'priest'})
ACCEL.update([PRIEST,PETAL,VAULT,GRIM,AMBER,OPAL])
DRAW.add(CHORUS)

core_early=["Avacyn's Pilgrim",'Birds of Paradise',NH,'Delighted Halfling',EL,EM,FY,sol,AS,TV]
other_mana=['Bloom Tender',her,KIN,kat,I,EV,alarm]
incumbent_nonland=core_early+other_mana
incumbent_land=[CRAD,CITY]
assert all(n in F for n in incumbent_nonland+incumbent_land)
non_gc_entrants=[L,FS,FW,SKY,GG,WG,US,DRUM,ARBOR,BOREAL,LOAM,PRIEST,CHORUS,PETAL]
gc_artifacts=[CM,MD,AMBER,OPAL,VAULT,GRIM]
gc_lands=[TOMB,CAV,SANCTUM,WORKSHOP]
assert not set(non_gc_entrants+gc_artifacts+gc_lands)&set(F)
categories.mana.update(incumbent_nonland+non_gc_entrants+gc_artifacts)

DRANNITH='Drannith Magistrate'
gc_old=[A,DRANNITH,fg,TP,TOR,CRAD]
assert all(n in F for n in gc_old)
gc_replace={A:'Loran of the Third Path',DRANNITH:H,fg:'Delay',TP:CC,TOR:KD}
assert all(n not in F for n in gc_replace.values())

class FullRamp(CompareRamp):
 def __init__(g,s,*args,**kw):
  g.pref_seed=s;g.opening_caverns=False
  super().__init__(s,*args,**kw)
 def opening(g):
  super().opening()
  if CAV in g.hand and g.pref_seed%4!=0:
   g.hand.remove(CAV)
   eligible=[n for n in g.hand if n!=cmd]
   discard=min(eligible,key=g.bottom_score)
   g.hand.remove(discard)
   Game.playland(g,CAV)
   g.board[-1]['luck']=True
   g.opening_caverns=True
 def staticcols(g,n):
  if n==CAV:return set('WURG') if g.opening_caverns or n in g.hand and g.pref_seed%4!=0 else set()
  if n==SANCTUM:return {'W'}
  return super().staticcols(n)
 def land_options(g,p,forcard=None):
  if p['n']==CAV:return (list('WURG') if p.get('luck') else ['C']),''
  if p['n']==SANCTUM:
   n=sum('Enchantment' in typ(q['n']) for q in g.board if not q['token'])
   return (['W'*n] if n else []),''
  if p['n']==WORKSHOP:
   return (['CCC'] if forcard and 'Artifact' in typ(forcard) else []),'artifact'
  return super().land_options(p,forcard)
 def sources(g,n):
  extra={VAULT,GRIM,AMBER,OPAL,PETAL,PRIEST}
  src=[z for z in super().sources(n) if z[0]['n'] not in extra]
  for p in g.board:
   name=p['n']
   if p['tap']:continue
   opts=[]
   if name==PRIEST and g.ready(p):
    k=sum(q['cre'] and not q['token'] and 'Elf' in typ(q['n']) for q in g.board)
    if k:opts=['G'*k]
    if g.has(EV) or g.has(CHORUS) or g.has(I) and iscre(n):opts+=list('WURG')
   elif name in (VAULT,GRIM) and not p.get('exhausted'):
    opts=['CCC']
   elif name==AMBER:
    options={c for q in g.board if not q['token'] and ('Creature' in typ(q['n']) or 'Planeswalker' in typ(q['n'])) and 'Legendary' in typ(q['n']) for c in spellcols(q['n'])}
    opts=sorted(options)
   elif name==OPAL and sum(q['token']=='golem' or (not q['token'] and 'Artifact' in typ(q['n'])) for q in g.board)>=3:
    opts=list('WURG')
   elif name==PETAL:opts=list('WURG')
   if not opts:continue
   if g.has(KIN) and not p['land']:
    opts=[o+c for o in opts for c in dict.fromkeys(o)]
   src.append((p,tuple(opts),'gc_special' if name in (VAULT,GRIM,AMBER,OPAL) else 'ramp_special'))
  return src
 def pay(g,plan):
  src,used=plan[:2]
  exhausted=[src[i][0] for i in used if src[i][0] and src[i][0]['n'] in (VAULT,GRIM)]
  petal=[src[i][0] for i in used if src[i][0] and src[i][0]['n']==PETAL]
  ancient=sum(bool(src[i][0] and src[i][0]['n']==TOMB) for i in used)
  super().pay(plan)
  g.life-=2*ancient
  for p in exhausted:p['exhausted']=True
  for p in petal:
   if p in g.board:g.board.remove(p);g.grave.append(PETAL)
 def priority(g,n):
  if n in (PRIEST,CHORUS):return 10 if g.turn<=4 else 5
  if n in (AMBER,OPAL,VAULT,GRIM,PETAL):return 11 if g.turn<=4 else 5
  return super().priority(n)
 def cast(g,n,plan):
  if g.lib and g.lib[-1]==n and n not in g.hand and n not in g.firsthandturn:
   g.access(n,'engine')
  return super().cast(n,plan)
 def hero(g,t,e):
  if any(p['n']==VAULT and p.get('exhausted') for p in g.board):g.life-=1
  super().hero(t,e)
 def results(g):
  r=super().results()
  r[11]['cavernsOpening']=g.opening_caverns
  return r

def deckswap(d,out,inc):
 assert out in d and inc not in d
 v=[inc if n==out else n for n in d]
 assert len(v)==len(set(v))==99
 return v

def count_gc(d):
 return len(set(d)&set(gc_old+gc_artifacts+gc_lands))

if __name__=='__main__':
 print('F36:',len(F),sum(map(landopt,F)),count_gc(F),'nonland ramp',len(incumbent_nonland),'land ramp',len(incumbent_land))
