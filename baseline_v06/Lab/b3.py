from portable_updates import PortableUpdates
"""Abstract Commander opponents. No opponent decks, libraries or card scripts.
Mana counters represent untapped sources, not floating mana. One shared policy
for all four seats. All numeric rates are modelling assumptions.
"""
from dataclasses import dataclass,field
from collections import Counter
import random,json
from copy import deepcopy

PROFILES=('aggro','stompy','control_combo','voltron')
@dataclass(frozen=True)
class Profile:
 development:float
 ramp:float
 draw:float
 answers:float
 body:int
 rebuild:float
@dataclass
class Config:
 aggro_token_chance:float=1.0
 ghalta_cast_max:int=5
 combo_window_start:int=8
 combo_window_base:float=.35
 combo_window_growth:float=.075
 combo_share:float=.20
 voltron_share:float=.20
 voltron_repeat_penalty:float=1.0
 voltron_removal_chance:float=.60
 combo_access_rate:float=.10
 combo_engine_bonus:float=.02
 combo_access_cap:float=.65
 buff_access:dict=field(default_factory=lambda:{'aggro':.16,'stompy':.13})
 buff_board_min:dict=field(default_factory=lambda:{'aggro':4,'stompy':3})
 aggro_preserve_tokens:bool=False
 extra_token_board_limit:int | None=5
 extra_token_chance:float=.50
 buff_cost:int=5
 limit:int=30
 profiles:dict=field(default_factory=lambda:{
  'aggro':Profile(.98,.15,.20,.12,2,.65),
  'stompy':Profile(.75,.55,.25,.13,4,.65),
  'control_combo':Profile(.55,.35,.60,.78,2,.75),
  'voltron':Profile(.60,.35,.28,.32,3,.70),
})
from core import Table as Base, Piece, State, COST

class Table(PortableUpdates,Base):
 allowed=PROFILES
 default_config=Config
 postcombat=True
 control_profiles=('control_combo',)
 def setup_seats(self):
  seed=self.seed
  for p in self.players:
   if p.archetype=='control_combo':
    p.defense_style='flyer' if random.Random(seed*1009+p.seat*31).random()<.4 else 'fort'
   if p.seat==0:continue
   p.answers.update({'remove':1,'protect':1} if p.archetype!='control_combo' else {'counter':1,'remove':1})
   p.remove_specs.append(('any','exile'))
 def refresh_modifiers(self):
  if getattr(self,'_jetmir_combat',False):self.update_jetmir()
 def equipment_income(self,i,attacks):
  if self.players[i].archetype=='voltron':
   for a,j in attacks:
    if a.commander:
     n=len(self.attachments(a));self.players[i].stock+=n
     if n:self.note('draw_resources',player=i,amount=n,reason='equipped_attack')
 def policy_bonus(self,i,j,a,bs,damage,lethal,forced):
  extra=0
  if self.cfg.aggro_preserve_tokens and self.players[i].archetype=='aggro' and not forced:
   from aggro_policy import worthwhile_aggro_attack,aggro_target_bonus
   if not worthwhile_aggro_attack(self,a,bs,damage,lethal):return None
   extra=aggro_target_bonus(self,a,j,bs)
  if self.players[i].archetype=='voltron' and j in self.players[i].last_attack_targets:
   extra-=self.cfg.voltron_repeat_penalty
  return extra
 def combo_ready(self,i):return len(self.combo_parts(i))>=3
 def combo_attempt_ready(self,i):
  p=self.players[i]
  return (self.combo_ready(i) and p.turns>=p.combo_last_part_turn
          and p.turns>p.combo_last_attempt_turn and p.stock>0
          and (p.archetype!='control_combo' or p.combo_window))
 def attempt_combo(self,i):
  p=self.players[i]
  if not self.combo_attempt_ready(i) or not self.can_spend(i,self.combo_cost(i)):return False
  self.spend(i,self.combo_cost(i),'combo');self.stock(i,1,'combo_payoff')
  p.combo_last_attempt_turn=p.turns
  return self.stop_combo(i)
 def combo_cost(self,i):return 3+len([x for x in self.pieces(kind='stax') if self.owner(x)!=i])
 def stop_combo(self,i):
  parts=self.combo_parts(i)
  if len(parts)<3:return False
  self.stats['combo_attempt']+=1;self.note('combo_attempt',player=i,parts=[x.uid for x in parts])
  for j in self.order_after(i):
   p=self.players[j]
   if self.can_spend(j,2) and p.answers['counter'] and self.answer(j,'counter','combo'):
    self.stats['combo_stopped']+=1;self.note('combo_stopped',player=i,by=j,mode='counter');return True
   opts=[x for x in parts if self.removal_legal(j,x)]
   if opts and self.can_spend(j,2) and p.answers['remove'] and self.answer(j,'remove','combo'):
    x=opts[-1];mode=self.removal_spec(j)[1]
    if self.players[j].remove_specs:self.players[j].remove_specs.pop(0)
    if not self.targeted(j,x,mode):continue
    self.stats['combo_stopped']+=1;self.note('combo_stopped',player=i,by=j,mode='remove');return True
  self.winner=i;self.reason='combo';self.stats['combo_success']+=1
  self.note('win',player=i,route='combo');return True
 def start(self,i):
  p=self.players[i];self.active=i;p.turns+=1;p.combo_parts_this_turn=0
  for x in p.board:
   x.phased=False;x.tapped=False;x.shield='';x.damage=0
  p.rocks=len(self.pieces(i,'mana_rock'));p.mana=p.lands+p.rocks
  # Abstract card income. All spending, including answers, comes from stock.
  income=1+sum(x.kind=='engine' for x in self.pieces(i))
  p.stock+=income
  self.note('start',player=i,mana=p.mana,stock=p.stock,life=[x.life for x in self.players],
   board=[dict(id=x.uid,owner=self.owner(x),kind=x.kind,power=x.power,tough=x.tough,
               traits=list(x.traits),tapped=x.tapped,commander=x.commander) for x in self.pieces()])
  # One land drop; lands are funded by the same resource pool as actions.
  if p.stock and p.lands<8 and self.stock(i,1,'land'):
   p.lands+=1;p.mana+=1
  if p.archetype=='control_combo':
   # One window roll per turn; readiness checks do not reroll it.
   p.combo_window=p.turns>=self.cfg.combo_window_start and self.r.random()<min(.92,self.cfg.combo_window_base+self.cfg.combo_window_growth*(p.turns-self.cfg.combo_window_start)+.02*len(self.pieces(i,'engine')))
  if p.archetype=='control_combo' and p.combo_access<2:
   # Abstract access to a relevant component, funded on deployment.
   chance=min(self.cfg.combo_access_cap,self.cfg.combo_access_rate+.045*(p.turns-1)+self.cfg.combo_engine_bonus*len(self.pieces(i,'engine')))
   if self.r.random()<chance:
    p.combo_access+=1;self.note('component_access',player=i)
  if p.archetype in self.cfg.buff_access and not p.buff_seen:
   if self.r.random()<self.cfg.buff_access[p.archetype]:
    p.buff_seen=True;self.note('board_buff_access',player=i,turn=p.turns)
  self.restock(i)
 def restock(self,i):
  p=self.players[i];prof=self.cfg.profiles[p.archetype]
  # Convert a resource into a finite, specified response opportunity.
  if p.stock>1 and sum(p.answers.values())<3 and self.r.random()<prof.answers:
   kinds=['remove','counter','wipe','protect']
   weights=[5,4,4,2] if p.archetype=='control_combo' else [5,1,1,3]
   kind=self.r.choices(kinds,weights)[0]
   if self.stock(i,1,'prepare_'+kind):
    p.answers[kind]+=1
    if kind=='remove':
     p.remove_specs.append((self.r.choice(['any','creature','artifact','enchantment']),
                            self.r.choice(['destroy','exile','bounce'])))
    if kind=='wipe':
     p.wipe_modes.append((self.r.choice(['destroy','destroy','exile','bounce','sacrifice','phase']),self.r.random()<.25))
 def develop(self,i):
  p=self.players[i];pr=self.cfg.profiles[p.archetype]
  # One abstract finisher card. Access accumulates over turns; the board
  # threshold controls casting, and the spell can be countered.
  if (p.archetype in self.cfg.buff_board_min and p.buff_seen and not p.buff_used
      and getattr(self,'phase','main')=='main'
      and len(self.units(i))>=self.cfg.buff_board_min[p.archetype]
      and p.stock>0 and self.can_spend(i,self.cfg.buff_cost)):
   self.spend(i,self.cfg.buff_cost,'board_buff');self.stock(i,1,'board_buff')
   p.buff_used=True
   self.note('board_buff_cast',player=i,turn=p.turns)
   if not self.counter_development(i,'spell'):
    for x in self.units(i):
     self.buff_effects[x.uid]=('trample' in x.traits)
     x.power+=2;x.tough+=2
     if 'trample' not in x.traits:x.traits+=('trample',)
    self.note('board_buff_resolved',player=i,targets=[x.uid for x in self.units(i)])
  # One opportunity per development call to answer a growing Voltron threat.
  if p.answers['remove'] and self.can_spend(i,2):
   threats=[x for x in self.units() if self.owner(x)!=i and x.commander
            and self.players[self.owner(x)].archetype=='voltron'
            and (x.power>=7 or max((self.players[j].cmd_damage[x.uid] for j in self.live()),default=0)>=10)
            and self.removal_legal(i,x)]
   if threats and self.r.random()<self.cfg.voltron_removal_chance:
    x=max(threats,key=self.value);mode=self.removal_spec(i)[1]
    if self.answer(i,'remove','voltron'):
     if p.remove_specs:p.remove_specs.pop(0)
     self.targeted(i,x,mode)
  # Commander deployment and combo pieces share the same resources as other actions.
  for _ in range(4):
   if self.winner is not None:break
   if self.combo_attempt_ready(i) and self.can_spend(i,self.combo_cost(i)):
    self.attempt_combo(i)
    if self.winner is not None:return
   opts=[]
   if p.rocks<3 and p.lands+p.rocks<8 and self.can_spend(i,2):opts.append(('ramp',pr.ramp*8,2))
   if self.can_spend(i,3) and len(self.pieces(i,'engine'))<(2 if p.archetype=='control_combo' else 1):opts.append(('engine',pr.draw*6,3))
   if self.can_spend(i,3) and not self.pieces(i,'stax') and p.archetype=='control_combo':
    opts.append(('stax',2 if any(self.combo_ready(j) for j in self.live() if j!=i) else 3.8,3))
   if p.archetype=='control_combo':
    if p.defense_style=='fort' and not any('attack_tax' in z.traits for z in self.pieces(i)) and self.can_spend(i,3):
     opts.append(('fort',3.6,3))
    if (p.defense_style=='flyer' and p.turns>=5 and not any('attack_tax' in z.traits for z in self.pieces(i))
        and self.can_spend(i,6)):
     opts.append(('tax_flyer',3.5,6))
   if p.archetype=='control_combo' and p.combo_access and p.combo_parts_this_turn<(2 if p.turns>=7 else 1) and len(self.combo_parts(i))<3 and self.can_spend(i,3):
    opts.append(('part',7,3))
   if p.answers['wipe'] and self.can_spend(i,5):
    mode,asym=p.wipe_modes[0] if p.wipe_modes else ('destroy',False)
    gain=self.wipe_value(i,mode,asym)
    if gain>=4:opts.append(('wipe',min(11,5+gain*.22),5))
   if p.answers['remove'] and self.can_spend(i,2):
    targets=[x for x in self.pieces() if self.owner(x)!=i and x.kind in ('unit','engine','part','stax','gear','fort','mana_rock') and self.removal_legal(i,x)]
    threshold=6 if p.archetype=='control_combo' else 7
    if targets and max(self.value(x)+getattr(x,'priority',0) for x in targets)>=threshold:
     opts.append(('remove',5.5 if p.archetype=='control_combo' else 3.6,2))
   if p.stock<=2 and self.can_spend(i,3):opts.append(('draw',pr.draw*7+1,3))
   if self.can_spend(i,2):opts.append(('unit',pr.development*5,2))
   if not any(x.commander for x in p.board):
    cost=self.commander_cost(i)
    if self.can_spend(i,cost) and self.commander_wanted(i,cost):
     score=pr.development*5+2
     if p.archetype=='aggro':
      n=len(self.units(i))+1
      score=15 if n>=6 else 11 if n>=3 else 7
     opts.append(('commander',score,cost))
   if p.archetype=='voltron':
    cmd=next((x for x in self.units(i) if x.commander),None)
    if cmd and self.can_spend(i,2) and any(g.attached_to!=cmd.uid for g in self.pieces(i,'gear')):
     opts.append(('equip',5,2))
    if cmd and len(self.pieces(i,'gear'))<3 and self.can_spend(i,2):
     opts.append(('gear',3.2,2))
   if not opts:break
   # Reserve mana when a publicly assembled combo threatens the table.
   danger=any(self.combo_ready(j) for j in self.live() if j!=i)
   reserve=2 if danger and (p.answers['counter'] or p.answers['remove']) else 0
   tax=sum(x.kind=='stax' for x in self.pieces() if self.owner(x)!=i)
   opts=[(k,v,c+(tax if k in ('ramp','engine','stax','fort','part','draw') else 0)) for k,v,c in opts]
   opts=[x for x in opts if self.can_spend(i,x[2]) and
      (p.stock>0 or x[0] in ('commander','remove','wipe','equip')) and
      (p.mana-x[2]>=reserve or x[0] in ('remove','wipe'))]
   if not opts:break
   kind,score,cost=max(opts,key=lambda x:x[1])
   if kind=='wipe':
    # Assess before paying; a wipe that is declined retains its resources.
    mode,asym=p.wipe_modes[0] if p.wipe_modes else ('destroy',False)
    if self.wipe(i,mode,asym,paid_action=True) and p.wipe_modes:p.wipe_modes.pop(0)
    continue
   if kind=='remove':
    if not self.answer(i,'remove','develop'):break
    x=self.choose_target(i,[z for z in targets if self.value(z)+getattr(z,'priority',0)>=threshold]);mode=self.removal_spec(i)[1]
    if p.remove_specs:p.remove_specs.pop(0)
    self.targeted(i,x,mode);continue
   if kind=='equip':
    cmd=next(x for x in self.units(i) if x.commander)
    g=next(g for g in self.pieces(i,'gear') if g.attached_to!=cmd.uid)
    self.equip(i,g,cmd);continue
   self.spend(i,cost,kind)
   if kind=='commander':p.cmd_casts+=1
   else:self.stock(i,1,kind)
   if kind=='part':
    p.combo_access-=1;p.combo_last_part_turn=p.turns;p.combo_parts_this_turn+=1
   if self.counter_development(i,{'tax_flyer':'unit','fort':'spell','ramp':'spell'}.get(kind,kind)):continue
   if kind=='ramp':self.add_rock(i);self.note('ramp',player=i)
   elif kind=='engine':self.add(i,'engine')
   elif kind=='stax':self.add(i,'stax')
   elif kind=='fort':self.add(i,'fort',traits=('attack_tax',))
   elif kind=='tax_flyer':self.add(i,'unit',4,5,('flying','attack_tax'))
   elif kind=='part':
    self.add(i,'part')
   elif kind=='draw':
    p.stock+=2;self.note('draw_resources',player=i,amount=2)
   elif kind=='gear':
    n=self.r.random()
    power,tough,traits=(1,1,()) if n<.60 else (2,1,()) if n<.90 else (1,2,('flying',))
    self.add(i,'gear',power,tough,traits)
   elif kind=='commander' and p.archetype in ('stompy','aggro'):
    if p.archetype=='stompy':
     self.add(i,'unit',12,12,('trample','ghalta'),commander=True)
     self.note('named_commander',player=i,name='Ghalta, Primal Hunger',cost=cost)
    else:
     self.add(i,'unit',5,4,('jetmir',),commander=True)
     self.note('named_commander',player=i,name='Jetmir, Nexus of Revels',cost=cost)
     self.respond_to_jetmir(i,next(x for x in self.units(i) if x.commander))
   else:
    cmd=kind=='commander'
    body=2 if cmd and p.archetype=='voltron' else pr.body+(2 if cmd else 0)
    traits=[]
    if p.archetype=='voltron' and cmd:traits=['trample']
    elif p.archetype=='stompy':traits=['trample']
    elif p.archetype=='aggro' and p.turns%2==0:traits=['haste']
    self.add(i,'unit',body,body,traits,commander=cmd)
    if p.archetype=='aggro' and p.stock and p.mana>=1 and self.r.random()<self.cfg.aggro_token_chance:
     self.spend(i,1,'tokens');self.stock(i,1,'tokens');self.add(i,'unit',1,1,token=True)
     if (self.cfg.extra_token_board_limit is None or len(self.units(i))<self.cfg.extra_token_board_limit) and self.r.random()<self.cfg.extra_token_chance:self.add(i,'unit',1,1,token=True)
  # Combo attempts also occur after the final development action.
  if self.winner is None and self.combo_attempt_ready(i) and self.can_spend(i,self.combo_cost(i)):
   self.attempt_combo(i)
 def respond_to_jetmir(self,i,x):
  # Respond on entry using available interaction, in turn order.
  for j in self.order_after(i):
   if self.owner(x) is None:return
   if j==0 and hasattr(self,'react_jetmir'):
    self.react_jetmir(x);continue
   p=self.players[j]
   if p.answers['remove'] and self.can_spend(j,2) and self.removal_legal(j,x):
    mode=self.removal_spec(j)[1]
    if self.answer(j,'remove','jetmir_entry'):
     if p.remove_specs:p.remove_specs.pop(0)
     self.note('jetmir_response',player=j,mode=mode)
     self.targeted(j,x,mode)
 def commander_cost(self,i):
  p=self.players[i]
  if p.archetype=='stompy':
   power=sum(x.power for x in self.units(i))
   return self.commander_price(i,12,max(0,power),2)
  return self.commander_price(i,4)
 def commander_wanted(self,i,cost):
  p=self.players[i]
  if p.archetype=='stompy':return cost<=self.cfg.ghalta_cast_max
  if p.archetype=='aggro':return True
  return True
 def update_jetmir(self):
  # Reconcile only this aura's contribution, preserving other modifications.
  old=getattr(self,'_jetmir_mod',{})
  for x,bonus,traits in old.values():
   x.power-=bonus
   x.traits=tuple(t for t in x.traits if t not in traits)
  new={}
  for p in self.players:
   units=self.units(p.seat)
   if not any('jetmir' in x.traits for x in units):continue
   n=len(units);bonus=int(n>=3)+int(n>=6)+int(n>=9)
   traits=tuple(t for threshold,t in ((3,'vigilance'),(6,'trample'),(9,'double')) if n>=threshold)
   for x in units:
    added=tuple(t for t in traits if t not in x.traits)
    x.power+=bonus;x.traits+=added
    new[x.uid]=(x,bonus,added)
  self._jetmir_mod=new
 def combat(self,i):
  self._jetmir_combat=True
  self.update_jetmir()
  try:return self._combat(i)
  finally:
   self._jetmir_combat=False
   for x,bonus,traits in getattr(self,'_jetmir_mod',{}).values():
    x.power-=bonus;x.traits=tuple(t for t in x.traits if t not in traits)
   self._jetmir_mod={}
def sample_profiles(seed,config=None):
 cfg=config or Config();r=random.Random(seed)
 assert 0<=cfg.combo_share<=1 and 0<=cfg.voltron_share<=1 and cfg.combo_share+cfg.voltron_share<=1
 others=[p for p in PROFILES if p not in ('control_combo','voltron')]
 def draw():
  n=r.random()
  if n<cfg.combo_share:return 'control_combo'
  if n<cfg.combo_share+cfg.voltron_share:return 'voltron'
  return r.choice(others)
 return ('pilot',)+tuple(draw() for _ in range(3))

def calibrated():
 from dataclasses import replace
 c=Config(aggro_token_chance=.40,extra_token_chance=.20,extra_token_board_limit=None,
          aggro_preserve_tokens=True,combo_window_start=11,combo_window_base=.25,
          combo_window_growth=.065,combo_access_rate=.06,buff_access={'aggro':.08,'stompy':.16})
 for key,changes in [('aggro',dict(development=1.15)),('stompy',dict(development=.82)),
                     ('voltron',dict(development=.68,ramp=.40,answers=.35)),
                     ('control_combo',dict(answers=.52))]:
  c.profiles[key]=replace(c.profiles[key],**changes)
 return c
