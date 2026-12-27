import json,sys,itertools,traceback,re
from functools import lru_cache
from collections import Counter
from all_ramp import FullRamp
from sim import *
from aragorn_main import MAIN_DECK
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'Lab'))
from b3 import Table,calibrated,PROFILES
from portable_updates import is_noncreature_spell
from common import *
from card06 import Cards06
COL=frozenset("WURG")
PIPS={n:re.findall(r'\{([^}]+)\}',cost(n)) for n in MAIN_DECK if not landopt(n)}
DRAW_ALL=set(DRAW)|{'Archivist of Oghma','Mentor of the Meek','Welcoming Vampire',"Tocasia's Welcome"}
def options(n,available,prior=None):
 if n in FETCH:
  out=[]
  for target in available:
   if target in FETCH or target in MDFC or target not in LANDS:continue
   if not set(FETCH[n])&set(typ(target).split(' — ')[-1].split()):continue
   out.extend(options(target,available-{target},prior))
  return tuple(out)
 if n in MDFC: return ((n,frozenset(MDFC[n]),'',n=='Witch Enchanter'),)
 val=LANDS.get(n,'')
 tapped=n in TAPPED
 if val=='pool':
  cs=prior[1] if prior else frozenset()
  return ((n,cs|{'C'},'',tapped),)
 if val=='verge':
  types=set(typ(prior[0]).split(' — ')[-1].split()) if prior else set()
  return ((n,frozenset('GW' if types&{'Forest','Plains'} else 'G'),'',tapped),)
 if val=='human':return ((n,COL|{'C'},'human',tapped),)
 if val=='plaza':return ((n,COL|{'C'},'legend',tapped),)
 if val in ('tree','cradle'):return ((n,frozenset('C' if val=='tree' else ''),'',tapped),)
 return ((n,frozenset(val)&(COL|{'C'}),'',tapped),)
def payable(n,sources,x=0):
 p=PIPS[n];generic=sum(int(z) for z in p if z.isdigit())+p.count('X')*x
 symbols=[z for z in p if not z.isdigit() and z!='X']
 if generic+len(symbols)>len(sources):return False
 src=[]
 for _,colors,restrict,_ in sources:
  if restrict=='human' and not (iscre(n) and human(n)) or restrict=='legend' and 'Legendary' not in typ(n):
   colors=frozenset('C')
  src.append(colors)
 if sum(bool(x) for x in src)<generic+len(symbols):return False
 def rec(i,used):
  if i==len(symbols):return sum(bool(c) for j,c in enumerate(src) if j not in used)>=generic
  opts=set(symbols[i].split('/'))
  return any(j not in used and bool(c&opts) and rec(i+1,used|{j}) for j,c in enumerate(src))
 return rec(0,set())
@lru_cache(maxsize=40000)
def features(hand,deck):
 h=list(hand);lands=[n for n in h if landopt(n)];spells=[n for n in h if not landopt(n)]
 remaining=Counter(deck)-Counter(h);avail=frozenset(remaining)
 bestcolors=0;castable=set();zenith_ready=False
 for i,a in enumerate(lands):
  for oa in options(a,avail):
   if oa[1] and not oa[3]:
    castable.update(n for n in spells if payable(n,[oa],int('X' in PIPS[n])))
   rem=remaining.copy()
   if a in FETCH:
    rem[oa[0]]-=1
    if rem[oa[0]]<=0:del rem[oa[0]]
   sequences=[(oa,)]
   for j,b in enumerate(lands):
    if i==j:continue
    for ob in options(b,frozenset(rem),oa):
     sequences.append((oa,) if ob[3] else (oa,ob))
   for src in sequences:
    cols=set().union(*(s[1]&COL for s in src if not s[2]))
    bestcolors=max(bestcolors,min(len(cols),1 if len(lands)==1 else 4))
    castable.update(n for n in spells if payable(n,src,int('X' in PIPS[n])))
    if "Green Sun's Zenith" in spells and payable("Green Sun's Zenith",src,1):
     zenith_ready=zenith_ready or any(iscre(n) and mv(n)<=1 and '{G}' in cost(n) for n in rem if not landopt(n))
 early=sum(mv(n)<=2 and n in castable for n in spells)
 acc=sum(n in ACCEL and mv(n)<=2 and n in castable and n!="Green Sun's Zenith" for n in spells)
 if "Green Sun's Zenith" in spells and zenith_ready:acc+=1
 draw=any(n in DRAW_ALL and n in castable for n in spells)
 return len(lands),bestcolors,acc,early,draw
from card06 import Cards06
class HeroBehavior(Cards06):
 def draw(g,k=1,source=None):
  if hasattr(g,'table') and getattr(g.table,'pressure_pending',False):
   t=g.table;t.mirror();t.pressure_state=t.under_pressure(0);t.note('pressure_state',**t.pressure_state);t.pressure_pending=False
  if hasattr(g,'table'):
   for n in g.lib[-k:] if k>0 else []:g.table.note('drawcard',card=n,source=source,pressure=getattr(g.table,'pressure_state',{}))
  return super().draw(k,source)
 def cast_triggers(g,n):
  if hasattr(g,'table'):g.table.note('castcard',card=n)
  super().cast_triggers(n)
 def playland(g,n):
  if hasattr(g,'table') and not getattr(g,'fetching',False):g.table.note('drop',card=n)
  super().playland(n)
 def access(g,n,kind='other'):
  if hasattr(g,'table') and kind in ('return','tutor'):g.table.note('accesscard',card=n,source=kind)
  return super().access(n,kind)
 scenario_deck=MAIN_DECK
 def keep_score(self,h):
  l,c,a,e,d=features(tuple(sorted(h)),self.scenario_deck)
  if not l:return -9
  if l>5:return -4
  return (3 if 2<=l<=4 else 0)+min(c,4)*.55+min(a,2)*.8+min(e,3)*.45+int(d)*.8
 def damage(g,d,commander=False):
  old=g.hp[:];super().damage(d,commander)
  if g.opp>=0:
   for i,v in enumerate(old):
    g.table.players[i+1].life-=v-g.hp[i]
 def threat(g,i):
  return g.table.threat(i+1)+6*len(g.table.combo_parts(i+1))
 def destroyrock(g,n):
  t=g.table
  targets=[x for x in t.pieces() if t.owner(x) and bool(getattr(x,'card_types',set()) & {'artifact','enchantment'}) and t.legal(x,'destroy',0)]
  if targets:
   x=max(targets,key=lambda x:(getattr(x,'name','') in ('Assault','Sword'),x.kind=='part',t.value(x)))
   t.remove(x,'destroy',n,0)
  # No legal artifact or enchantment remains.
 def resolve(g,n):
  t=g.table
  if not g.silenced() and not g.muted and not g.safe:
   kind='commander' if n==cmd else 'unit' if iscre(n) else 'spell'
   if t.counter_development(0,kind):
    if not g.react(['Swan Song','Sink into Stupor']):t.note('unresolved',card=n);return
  super().resolve(n)
  t.note('resolvedcard',card=n)
 def combat(g):
  t=g.table
  foes=[i for i in g.live() if t.attack_tax(i+1)]
  g.avoid=[]
  if foes:
   # Do not attack through an unpaid tax.
   g.avoid=foes
  super().combat()
  g.avoid=[]
 def assign(g,p,live,hp,cd,groups):
  j=super().assign(p,live,hp,cd,groups)
  if j in g.avoid:
   free=[i for i in g.live() if i not in g.avoid]
   if free:return max(free,key=g.threat)
  return j
 def select_attack(g,a):
  chosen=super().select_attack(a)
  t=g.table;t.mirror()
  if not g.silenced() and not g.muted:
   for i in t.order_after(0):
    options=[t.links[q['id']] for q in chosen if q in g.board and t.value(t.links[q['id']])>=7 and t.removal_legal(i,t.links[q['id']])]
    if options and t.answer(i,'remove','combat'):
     x=max(options,key=t.value);mode=t.removal_spec(i)[1]
     if t.players[i].remove_specs:t.players[i].remove_specs.pop(0)
     t.targeted(i,x,mode)
   chosen=[q for q in chosen if q in g.board]
  if g.live() and set(g.live())==set(g.avoid):
   kept=[]
   for p in sorted(chosen,key=g.strength,reverse=True):
    plan=g.paycost((max(g.table.attack_tax(i+1) for i in g.live()),[],[]),[x["id"] for x in chosen])
    if not plan:break
    g.pay(plan);kept.append(p)
   return kept
  return chosen
def hero_with_policy(policy):
 # Policies are cooperative mixins. Card mechanics remain ahead of policy
 # methods in the MRO, and the common game remains the final fallback.
 return type("Hero", (HeroBehavior, policy, FullRamp), {})

from aragorn_policy06 import AragornPolicy06
Hero = hero_with_policy(AragornPolicy06)

class Adapter:
 def damage_prevented(t,i):return i==0 and t.g.ringguard
 def __init__(t,seed,pod,hero_class=None):
  super().__init__(['pilot',*pod],seed,calibrated() if t.postcombat else t.default_config())
  g=t.g=(hero_class or Hero)(seed,'B4',custom=list(MAIN_DECK));g.table=t
  for rival in g.rivals:rival.enabled=False;rival.combo=False;rival.notice=False
  assert g.seat==seed%4 and cmd not in g.lib+g.hand and len(g.initial)==7-max(0,g.mulls-1)
  t.links={};t.shields=set();t.phased=[];t.pre={}
  t.note('keep',cards=g.initial[:],seat=g.seat)
 def pull(t):
  g=t.g;t.pre={}
  for i,p in enumerate(t.players[1:]):
   g.hp[i]=p.life if p.alive else 0;g.lands[i]=p.lands;g.mana[i]=p.mana;g.rocks[i]=p.rocks;g.units[i]=[]
   g.chiefs[i]=any(x.commander for x in t.units(i+1))
   for x in t.units(i+1):
    u=[x.power,int('flying' in x.traits),x.tapped,x.entered]+(['chief'] if x.commander else [])
    g.units[i].append(u);t.pre[id(u)]=(u,x,i)
 def push(t):
  g=t.g
  for i,p in enumerate(t.players[1:]):
   if p.alive:p.life=g.hp[i]
   t.sync_rocks(i+1,g.rocks[i])
  for i,p in enumerate(t.players[1:]):
   if p.alive and g.cd[i]>=21 and t.players[0].commander_id:p.cmd_damage[t.players[0].commander_id]=g.cd[i]
  for u,x,i in t.pre.values():
   if not any(y is u for y in g.units[i]):t.remove(x,'destroy','combat',0)
   else:x.tapped=u[2]
  t.mirror();t.check()
 def mirror(t):
  g=t.g;p=t.players[0];p.life=g.life if not g.libraryloss else 0
  p.board=[]
  for q in g.board:
   if q['land'] or (not q['cre'] and 'Enchantment' not in typ(q['n']) and 'Artifact' not in typ(q['n'])):continue
   n=q['n'];kind='unit' if q['cre'] else 'engine'
   if q['id'] not in t.links:
    x=super().add(0,kind,commander=n==cmd,token=bool(q['token']));t.links[q['id']]=x;p.board.remove(x)
   x=t.links[q['id']];x.ref=q;x.kind=kind;x.tapped=q['tap']
   x.card_types=({'creature'} if q['token'] else
                 set(typ(n).split(' — ')[0].lower().split()) &
                 {'creature','artifact','enchantment','planeswalker','land','battle'})
   if q['cre']:x.card_types.add('creature')
   if q['token'] in ('golem','artifact_soldier'):x.card_types.add('artifact')
   if q['cre']:
    x.power=g.effective_power(q);x.tough=g.effective_toughness(q)
    x.traits=tuple(k for k,v in [('flying',n=='Birds of Paradise'),('first',g.first(q)),('double',g.jet()==3),('lifelink',n in ('Paladin Danse, Steel Maverick','Dennick, Pious Apprentice') or q['human'] and g.has("Greymond, Avacyn's Stalwart")),('hexproof',g.shroud(q)),('indestructible',n=='Toski, Bearer of Secrets' and not g.orb)] if v)
   x.traits+=tuple({'G':'green','B':'black','R':'red','W':'white','U':'blue'}[c] for c in spellcols(n)) if not q['token'] else {'golem':('red','white'),'zombie':('black',),'artifact_soldier':(),'knight':('red','white')}.get(q['token'],('white',))
   p.board.append(x)

  wide=len(t.units(0))>=4
  for x in t.pieces(0):
   x.blocks={'Drannith Magistrate':('commander','grave'),'Containment Priest':('reanimate',),'Dennick, Pious Apprentice':('reanimate',),'Boromir, Warden of the Tower':('free',),'Lavinia, Azorius Renegade':('free',)}.get(x.ref['n'],())
   if x.ref['n']=='Dennick, Pious Apprentice':x.blocks+=('grave_target',)
   x.priority=5 if x.ref['n'] in ('Esper Sentinel','Captain Sisay','Katilda, Dawnhart Prime','Bloom Tender','Heronblade Elite','The Queen of Dale','The One Ring','Enduring Vitality') else 0
   if wide and x.ref['n'] in ('Kyler, Sigardian Emissary','Jetmir, Nexus of Revels',"Greymond, Avacyn's Stalwart"):x.priority=10
 def add(t,i,*a,**kw):
  x=super().add(i,*a,**kw)
  if i and x.kind=='unit' and t.g.has('Selvala, Heart of the Wilds'):
   others=[u.power for u in t.units() if u is not x and t.owner(u)!=0]+[t.g.effective_power(q) for q in t.g.creatures()]
   if x.power>max(others,default=-1):t.players[i].extra_draws+=1;t.note('selvala_opponent_draw',player=i)
  if i and x.kind=='unit' and t.g.has('Intruder Alarm'):
   for u in t.units():u.tapped=False
   t.g.alarm()
  return x
 def remove(t,x,mode,cause,actor):
  owner=t.owner(x);pilot=owner==0
  if pilot and x.ref not in t.g.board:return False
  if pilot and x.uid in t.shields and mode=='destroy':return False
  if not super().remove(x,mode,cause,actor):return False
  if owner and x.kind=='mana_rock':t.g.rocks[owner-1]=t.players[owner].rocks
  if pilot:
   q=x.ref;g=t.g
   if q in g.board:
    g.board.remove(q)
    if mode in ('destroy','sacrifice') and hasattr(g,'creature_died'):g.creature_died(q)
    if mode=='bounce':g.bounce(q)
    if mode=='phase' and not q['token']:t.phased.append(q)
    if q['n']=='Enduring Vitality' and mode in ('destroy','sacrifice'):g.restore()
   t.note('pilot_loss',name=q['n'],mode=mode)
  return True
 def compensation(self,j,name,x):
  if j:return super().compensation(j,name,x)
  if name=='Swords':self.g.life+=max(0,x.power)
  if name in ('Path','Trophy'):self.g.basic(name=='Path')
  if name in ('Gift','Beast'):self.g.replacement(name)
 def counter_development(self,i,kind):
  named=getattr(self,'blueprint_spell',None)
  if i and named and self.players[0].alive:
   choices=['Arcane Denial','Sink into Stupor']
   if named!='Aurelia':choices.insert(0,'Fierce Guardianship')
   if named in ('Assault','Will'):choices.insert(0,'Swan Song')
   n=self.g.react(choices)
   if n:
    if n=='Swan Song':self.add(i,'unit',2,2,('flying',),token=True)
    self.note('countered',player=i,by=0,kind=kind,card=n,target=named)
    return True
  if i and kind=='spell' and self.log[-1]['event']=='finisher_cast' and self.players[0].alive:
   n=self.g.react(['Swan Song','Sink into Stupor'])
   if n:
    if n=='Swan Song':self.add(i,'unit',2,2,('flying',),token=True)
    self.note('countered',player=i,by=0,kind='finisher',card=n);return True
  return super().counter_development(i,kind)
 def tax(self):return int(self.g.has('Thalia, Guardian of Thraben'))
 def check_hate(self,i,name):
  return self.g.has('Lavinia, Azorius Renegade') and self.players[i].lands<{'Rift':2,'Act':9,'Deluge':3}[name]
 def commander_wanted(t,i,cost):
  return not t.g.has('Drannith Magistrate') and super().commander_wanted(i,cost)
 def spend(t,i,cost,why):
  ok=super().spend(i,cost,why)
  line=t.plans[i]['line'] if why=='combo' and hasattr(t,'plans') and i in t.plans else None
  if ok and i and t.players[0].alive and is_noncreature_spell(why,line):
   p=t.players[i];g=t.g;g.mana[i-1]=p.mana
   g.enemycast(i-1);p.mana=max(0,g.mana[i-1])
  return ok
 def intercept(t,i,why,targets):
  if super().intercept(i,why,targets):return True
  ps=[x.ref for x in targets if t.owner(x)==0]
  ps=[q for q in ps if q in t.g.board]
  if not ps or not i:return False
  g=t.g;des=t.mode=='destroy'
  opts=g.options('spot' if why=='removal' else 'wipe',ps,des)
  if why=='wipe' and len(ps)<2 and not g.iskey(ps[0]):return False
  n,ids=g.defend(ps,opts,i-1)
  if n:
   if n in ('Boromir, Warden of the Tower','Paladin Danse, Steel Maverick'):
    t.players[0].board[:]=[x for x in t.players[0].board if x.ref in g.board]
   t.note('defend',name=n,against=why)
   if n=='Swan Song':t.add(i,'unit',2,2,('flying',),token=True)
   if n in ('Swan Song','Fierce Guardianship','Arcane Denial','Sink into Stupor'):return True
   if why=='removal':return True
   t.shields.update(t.links[k].uid for k in ids if k in t.links)
  return False
 def wipe(t,i,mode='destroy',*a,**kw):
  t.mode=mode;return super().wipe(i,mode,*a,**kw)
 def targeted(t,i,x,mode='exile'):
  t.mode=mode;return super().targeted(i,x,mode)
 def react_jetmir(t,x):
  t.spot(x)
 def spot(t,x):
  if not t.legal(x,'exile',0) or not t.players[0].alive:return
  n=t.g.react(['Swords to Plowshares','Path to Exile','Erode','Sink into Stupor'])
  if n:
   i=t.owner(x)
   if t.targeted(0,x,'bounce' if n=='Sink into Stupor' else 'exile'):
    if n=='Swords to Plowshares':t.players[i].life+=x.power
    if n in ('Path to Exile','Erode'):t.players[i].lands+=1
   t.note('pilot_interaction',name=n)
 def stop_combo(t,i):
  n=t.g.react(['Swan Song','Sink into Stupor']) if t.players[0].alive else None
  if n:
   t.note('combo_stopped',player=i,by=0,card=n)
   if n=='Swan Song':t.add(i,'unit',2,2,('flying',),token=True)
   return True
  return super().stop_combo(i)
 def roundtrip(t):
  g=t.g
  for rnd in range(1,31):
   g.round=t.round=rnd;g.lastturn=rnd
   if hasattr(t,'begin_round'):t.begin_round()
   for j in range(4):
    i=(j-g.seat)%4
    if i not in t.live():continue
    t.active=i;t.phase='main';t.shields.clear();g.seencast=set();g.pool=[];g.held=set();g.lock=set();g.floats=[]
    if g.pending:g.draw(source='Arcane Denial');g.pending=False
    t.pull()
    if i==0:
     t.players[0].turns+=1;g.board.extend(t.phased);t.phased=[]
     t.pressure_pending=True
     g.hero(rnd,4);t.push()
     assert cmd not in g.hand+g.lib and not (g.cmdcasts and g.cmdcasts!=sum(n==cmd for _,n in g.cast_log)), (cmd in g.hand, cmd in g.lib, g.cmdcasts, sum(n==cmd for _,n in g.cast_log))
     t.note('pilot',life=g.life,board=len(g.creatures()),hand=len(g.hand),hp=g.hp[:],casts=[x[1] for x in g.cast_log if x[0]==rnd])
    else:
     g.opp=i-1
     before=[x for x in t.units(i) if x.tapped] if g.has('Intruder Alarm') else []
     t.start(i)
     for x in before:x.tapped=True
     t.pull()
     if t.players[0].alive and rnd<=8 and g.has('Archivist of Oghma') and g.roll(37)<.20:
      g.draw(source='Archivist of Oghma');g.life+=1
     t.develop(i)
     if t.players[0].alive:
      opts=[x for x in t.units(i) if t.priority_target(i,x)]
      if opts and t.winner is None:t.spot(max(opts,key=t.value))
      t.mirror()
     t.check()
     if t.winner is None:
      old=t.players[0].life;count=len(t.log)
      t.combat(i)
      delta=t.players[0].life-old
      g.life+=delta
      if delta<0:g.monarch=False
      t.phase='postcombat'
      if t.winner is None and i in t.live() and t.postcombat:t.develop(i)
     if t.players[0].alive:t.mirror()
    t.finish();t.check()
    if t.winner==0:assert all(not x.alive for x in t.players[1:]) and t.players[0].alive
    if not t.players[0].alive:
     if not hasattr(t,'out'):
      t.out=rnd;g.hand.clear();g.board.clear();g.phased.clear();g.pending=False
    if getattr(t,'stop_on_pilot_loss',False) and not t.players[0].alive:
     t.winner=-2;t.reason='pilot_eliminated';return
    if t.winner is not None:return
  t.reason='limit'

class Match(Adapter,Table):pass
