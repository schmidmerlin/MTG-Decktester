"""Finite, colour-constrained opponent interaction pools.

Counts are design assumptions, sampled once per seat and game. Positions refer
to cards seen, not to extra cards generated when an answer is needed.
"""
from dataclasses import dataclass
import random

@dataclass(frozen=True)
class Spell:
 name:str
 cost:int
 mode:str='destroy'
 scope:str='any'
 speed:str='instant'
 others:bool=False

def S(name,cost,mode='destroy',scope='any',speed='instant',others=False):
 return Spell(name,cost,mode,scope,speed,others)

WHITE=[S('Swords to Plowshares',1,'exile','creature'),S('Path to Exile',1,'exile','creature'),
 S('Generous Gift',3),S('Fateful Absence',2,'destroy','creature')]
BLUE=[S('Pongify',1,'destroy','creature'),S('Reality Shift',2,'exile','creature'),S('Resculpt',2,'exile','artifact_creature')]
# Resculpt's disjunction is handled explicitly below.
GREEN=[S('Beast Within',3),S('Ram Through',2,'creature_damage','creature')]
RED=[S('Chaos Warp',3,'shuffle'),S('Abrade',2,'destroy','artifact_creature')]
BLACK=[S('Murder',3,'destroy','creature'),S('Infernal Grasp',2,'destroy','creature'),
 S('Anguished Unmaking',3,'exile','nonland')]
WIPES={
 'W':[S('Wrath of God',4,'destroy','creature','sorcery'),S('Austere Command',6,'destroy','creature','sorcery')],
 'U':[S('Evacuation',5,'bounce','creature','instant')],
 'B':[S('Toxic Deluge',3,'minus','creature','sorcery'),S('Damnation',4,'destroy','creature','sorcery')],
 'R':[S('Blasphemous Act',9,'damage','creature','sorcery'),S('Chain Reaction',4,'damage','creature','sorcery')],
 'G':[S("Ezuri's Predation",8,'fight_wipe','creature','sorcery',True)],
 'WU':[S('Supreme Verdict',4,'destroy','creature','uncounterable'),S('Farewell',6,'exile','creature','sorcery')],
}
PROTECTION={
 'W':S('Gods Willing',1,'protect'),
 'U':S('Shore Up',1,'protect'),
 'G':S('Tamiyo’s Safekeeping',1,'protect'),
 'B':S('Feign Death',1,'protect'),
}
COUNTERS=[S('Counterspell',2,'counter'),S('Arcane Denial',2,'counter'),
 S('Negate',2,'counter','noncreature'),S('Mana Drain',2,'counter'),
 S('An Offer You Can’t Refuse',1,'counter','noncreature'),S('Dovin’s Veto',2,'counter','noncreature')]
# Profile, colours, and inclusive library counts (spot, wipe, counter).
PROFILES={
 'aggro': [('RGW',(5,8),(1,3),(0,0))],
 'stompy':[('G',(3,6),(0,1),(0,0)),('RG',(4,7),(1,2),(0,0))],
 'control_combo':[('WUB',(7,11),(3,5),(3,6))],
 'voltron':[('RW',(5,8),(1,2),(0,0))],
 'board':[('RW',(5,8),(1,3),(0,0))],
 'ramp':[('RG',(4,7),(1,2),(0,0))],
 'artifacts':[('UR',(5,8),(1,2),(3,6))],
 'graveyard':[('BG',(5,8),(2,3),(0,0))],
 'spells':[('UR',(4,7),(1,2),(5,9))],
 'control':[('WUB',(8,12),(3,5),(5,9))],
}

def permits(scope,types):
 if scope=='any':return 'land' not in types
 if scope=='nonland' or scope=='permanent':return 'land' not in types
 if scope=='artifact_creature':return bool({'artifact','creature'} & types)
 return scope in types

def make_pool(profile,seed,seat):
 r=random.Random(seed*100003+seat*7919+41)
 colors,*counts=r.choice(PROFILES[profile])
 spots=sum((pool for color,pool in [('W',WHITE),('U',BLUE),('B',BLACK),('R',RED),('G',GREEN)]
            if color in colors),[])
 # Avoid off-colour cards in generic pools.
 if colors=='WUB':spots=[s for s in spots if s.name not in ('Dovin’s Veto',)]
 wipes=sum((WIPES[c] for c in ('W','B','R','G') if c in colors),[])
 if 'U' in colors:wipes+=WIPES['U']
 if 'W' in colors and 'U' in colors:wipes+=WIPES['WU']
 counters=[s for s in COUNTERS if 'W' in colors or s.name!='Dovin’s Veto'] if 'U' in colors else []
 cards=[]
 for kind,bounds,pool in zip(('remove','wipe','counter'),counts,(spots,wipes,counters)):
  n=r.randint(*bounds)
  if n and not pool:raise ValueError((profile,colors,kind))
  pool=list(pool);r.shuffle(pool)
  for j in range(n):
   # Distinct abstract copies represent similar effects, not duplicate singleton names.
   cards.append((kind,pool[j%len(pool)]))
 protection=[v for color,v in PROTECTION.items() if color in colors]
 if protection:
  for _ in range(r.randint(1,3)):
   cards.append(('protect',r.choice(protection)))
 positions=r.sample(range(1,100),len(cards))
 return colors,[dict(kind=k,spell=s,pos=p,used=False) for (k,s),p in zip(cards,positions)]

class ProfileAnswers:
 def init_answers(self):
  for p in self.players[1:]:
   p.profile_colors,p.response_pool=make_pool(p.archetype,self.seed,p.seat)
   p.answers.clear();p.remove_specs.clear();p.wipe_modes.clear()
   self.refresh_answers(p.seat)
 def refresh_answers(self,i):
  p=self.players[i]
  if not i or not hasattr(p,'response_pool'):return
  seen=7+p.turns+getattr(p,'extra_draws',0)
  p.answers.clear()
  for c in p.response_pool:
   if not c['used'] and c['pos']<=seen:p.answers[c['kind']]+=1
 def options(self,i,kind):
  p=self.players[i];seen=7+p.turns+getattr(p,'extra_draws',0)
  return sorted((c for c in p.response_pool if c['kind']==kind and not c['used'] and c['pos']<=seen),
                key=lambda c:(c['spell'].cost,c['pos']))
 def select_answer(self,i,kind,target=None):
  for c in self.options(i,kind):
   s=c['spell']
   if kind=='counter' and s.scope=='noncreature' and getattr(self,'counter_window','') in ('unit','commander'):continue
   if target is not None and not permits(s.scope,target.card_types):continue
   if s.speed=='sorcery' and kind=='remove' and self.active!=i:continue
   if target is not None and s.mode in ('fight','creature_damage') and not any(u.power>=target.tough for u in self.units(i)):continue
   if target is not None and not self.legal(target,s.mode,i):continue
   if self.can_spend(i,s.cost):return c
  return None
 def removal_spec(self,i):
  if not i:return super().removal_spec(i)
  c=self.select_answer(i,'remove')
  if not c:return ('unavailable','destroy')
  s=c['spell']
  return (s.scope,s.mode)
 def removal_legal(self,i,x):
  if not i:return super().removal_legal(i,x)
  c=self.select_answer(i,'remove',x)
  return bool(c and self.legal(x,c['spell'].mode,i))
 def answer(self,i,kind,why):
  if not i or not hasattr(self.players[i],'response_pool'):
   return super().answer(i,kind,why)
  target=getattr(self,'response_target',None) if kind=='remove' else None
  self.counter_window=why if kind=='counter' else ''
  c=self.select_answer(i,kind,target)
  self.counter_window=''
  if not c:return False
  s=c['spell']
  if not self.spend(i,s.cost,kind):return False
  c['used']=True;self.refresh_answers(i)
  self.stats['used_'+kind]+=1
  self.note('answer',player=i,kind=kind,reason=why)
  self.note('opponent_spell',player=i,name=s.name,kind=kind,cost=s.cost)
  return True

 def respond_remove(self,i,x,why):
  c=self.select_answer(i,'remove',x) if i and hasattr(self.players[i],'response_pool') else None
  if i and hasattr(self.players[i],'response_pool') and not c:return False
  mode=c['spell'].mode if c else self.removal_spec(i)[1]
  self.response_target=x
  try:
   if not self.answer(i,'remove',why):return False
  finally:self.response_target=None
  if mode in ('fight','creature_damage'):
   fighters=[u for u in self.units(i) if u.power>=x.tough]
   if not fighters:return False
   fighter=min(fighters,key=lambda u:u.power)
   self.mode='destroy'
   if self.intercept(i,'removal',[x]):return True
   if mode=='fight' and x.power>=fighter.tough:self.remove(fighter,'destroy','fight',self.owner(x))
   self.targeted(i,x,'destroy')
  elif mode=='transform':
   if self.intercept(i,'removal',[x]):return True
   x.card_types={'land'};x.kind='land';x.power=0;x.tough=0;x.traits=()
   self.note('transformed',id=x.uid,owner=self.owner(x))
  else:
   owner=self.owner(x)
   resolved=self.targeted(i,x,'exile' if mode=='shuffle' else mode)
   if resolved and c:
    name=c['spell'].name
    if name=='Swords to Plowshares':self.players[owner].life+=max(0,x.power)
    elif name=='Path to Exile':self.players[owner].lands+=1
    elif name in ('Beast Within','Generous Gift','Pongify'):
     self.add(owner,'unit',3,3,token=True)

  return True
 def profile_wipe(self,i):
  p=self.players[i]
  for c in self.options(i,'wipe'):
   s=c['spell']
   cost=max(1,9-len(self.units())) if s.name=='Blasphemous Act' else s.cost
   if not self.can_spend(i,cost):continue
   mode=s.mode
   if mode=='fight_wipe':
    targets=[x for x in self.units() if self.owner(x)!=i]
    if len(targets)<2:continue
    if not self.answer_specific(i,c,'wipe',cost):continue
    self.mode=mode
    if self.intercept(i,'wipe',targets):return True
    for x in targets:
     beast=self.add(i,'unit',4,4,token=True)
     if x.power>=4:self.remove(beast,'destroy','fight',self.owner(x))
     if 4>=x.tough:self.remove(x,'destroy','fight',i)
    self.note('wipe',player=i,mode=mode);return True
   if mode in ('damage','minus'):
    if mode=='minus' and p.life<2:continue
    threshold=min(p.life-1,max((x.tough for x in self.units() if self.owner(x)!=i),default=0)) if mode=='minus' else 13
    targets=[x for x in self.units() if x.tough<=threshold and (not s.others or self.owner(x)!=i)]
    gain=sum(self.value(x)*(1 if self.owner(x)!=i else -3) for x in targets)/3
    if gain<4 or not self.answer_specific(i,c,'wipe',cost):continue
    if mode=='minus':p.life-=threshold
    self.mode='destroy'
    if not self.intercept(i,'wipe',targets):
     for x in targets:self.remove(x,'destroy' if mode=='damage' else 'exile','wipe',i)
     self.note('wipe',player=i,mode=mode)
    return True
   if mode=='bounce' and s.name=='Aetherize':
    # Combat-only effect cannot be cast as a main-phase board wipe.
    continue
   if self.wipe_value(i,mode,s.others)<4:continue
   if not self.answer_specific(i,c,'wipe',cost):continue
   self.wipe(i,mode,s.others,force=True,uncounterable=s.speed=='uncounterable');return True
  return False
 def answer_specific(self,i,c,kind,cost=None):
  s=c['spell'];cost=s.cost if cost is None else cost
  if not self.spend(i,cost,kind):return False
  c['used']=True;self.refresh_answers(i)
  self.stats['used_'+kind]+=1
  self.note('answer',player=i,kind=kind,reason='develop')
  self.note('opponent_spell',player=i,name=s.name,kind=kind,cost=cost)
  return True

class HighAnswers(ProfileAnswers):
 def setup(self):
  super().setup()
  self.init_answers()
 def begin_round(self):
  self.focus=None;self.used_focus=False
  for i in range(1,4):self.refresh_answers(i)
 def start(self,i):
  super().start(i);self.refresh_answers(i)
 def available(self,i):
  return any(self.options(i,k) for k in ('remove','wipe','counter'))
 def spot_action(self,i,x):
  return self.respond_remove(i,x,'develop')
 def named_wipe(self,i):
  return self.profile_wipe(i)
 def contest(self,i,line,permanent):
  for j in self.order_after(i):
   if j==0:
    if not self.answer(0,'remove' if permanent else 'counter','combo'):continue
   elif permanent:
    targets=[x for x in self.pieces(i) if x.kind in ('unit','part')]
    if not targets or not self.respond_remove(j,targets[-1],'combo') or self.owner(targets[-1]) is not None:continue
   elif not self.answer(j,'counter','commander' if line=='commander' else 'unit' if line=='tap' else 'spell'):continue
   self.note('combo_stopped',player=i,by=j,mode='remove' if permanent else 'counter')
   return True
  return False
 def develop(self,i):
  p=self.players[i]
  if p.turns>=2:
   wiped=self.named_wipe(i)
   if not wiped:
    opts=[x for x in self.pieces() if self.owner(x)!=i and self.removal_legal(i,x)
          and self.target_score(i,x)>= (4 if p.archetype=='control' else 7)]
    if opts:self.spot_action(i,self.choose_target(i,opts))
  self.attempt(i)
  if self.winner is None:
   self.finisher(i)
   self.background(i)
