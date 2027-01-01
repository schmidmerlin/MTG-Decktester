"""Abstract Commander opponents. No opponent decks, libraries or card scripts.
Mana counters represent untapped sources, not floating mana. One shared policy
for all four seats. All numeric rates are modelling assumptions.
"""
from dataclasses import dataclass,field
from collections import Counter
import random,json
from copy import deepcopy

@dataclass
class Rules:
 limit:int=30

def modeled_mana_value(kind, traits=(), commander=False, token=False):
 """Printed mana value estimate for an abstract permanent, independent of cost paid."""
 if token:return 0  # ordinary tokens; copies must explicitly retain the copied value
 if 'ghalta' in traits:return 12
 if 'jetmir' in traits:return 4
 if commander:return 4
 return {'land':0,'mana_rock':2,'unit':2,'engine':3,'stax':3,
         'fort':3,'part':3,'gear':2}.get(kind,3)

@dataclass
class Piece:
 uid:int
 kind:str
 power:int=0
 tough:int=0
 traits:tuple=()
 entered:int=0
 tapped:bool=False
 shield:str=''
 phased:bool=False
 commander:bool=False
 damage:int=0
 attached_to:int=0
 base_power:int=0
 base_tough:int=0
 base_traits:tuple=()
 token:bool=False
 card_types:set=field(default_factory=set)
 mana_value:int=0
 mana_value_source:str='estimated'
@dataclass
class State:
 seat:int
 archetype:str
 life:int=40
 alive:bool=True
 turns:int=0
 lands:int=0
 rocks:int=0
 mana:int=0
 stock:int=7
 answers:Counter=field(default_factory=Counter)
 wipe_modes:list=field(default_factory=list)
 remove_specs:list=field(default_factory=list)
 board:list=field(default_factory=list)
 combo_access:int=0
 combo_window:bool=False
 combo_parts_this_turn:int=0
 defense_style:str='fort'
 combo_last_part_turn:int=-1
 combo_last_attempt_turn:int=-1
 last_attack_targets:tuple=()
 cmd_casts:int=0
 cmd_damage:Counter=field(default_factory=Counter)
 commander_id:int=0
 first_lost:int=None
 buff_seen:bool=False
 buff_used:bool=False

COST={'remove':2,'counter':2,'wipe':5,'protect':1,'stax':3,'combo':3}
class Table:
 allowed=()
 default_config=Rules
 postcombat=False
 control_profiles=()
 def damage_prevented(self,i):return False
 def setup_seats(self):pass
 def refresh_modifiers(self):pass
 def equipment_income(self,i,attacks):pass
 def policy_bonus(self,i,j,a,bs,damage,lethal,forced):return 0
 def __init__(self,profiles,seed=0,config=None):
  if len(profiles)!=4 or profiles[0]!='pilot' or not all(x in self.allowed for x in profiles[1:]):raise ValueError('Invalid pod')
  self.cfg=config or self.default_config()
  assert self.cfg.limit>=15
  self.r=random.Random(seed);self.seed=seed;self.round=0;self.active=0
  self.players=[State(i,p) for i,p in enumerate(profiles)]
  self.log=[];self.stats=Counter();self.uid=0;self.winner=None;self.reason='';self.first=None
  self.stack=[]
  self.buff_effects={}
  self.setup_seats()
 def note(self,event,**kw):self.log.append(dict(round=self.round,active=self.active,event=event,**kw))
 def live(self):return [p.seat for p in self.players if p.alive]
 def pieces(self,i=None,kind=None):
  return [x for p in self.players if p.alive and (i is None or p.seat==i)
          for x in p.board if not x.phased and (kind is None or x.kind==kind)]
 def owner(self,x):return next((p.seat for p in self.players if x in p.board),None)
 def add(self,i,kind,power=0,tough=0,traits=(),commander=False,token=False):
  self.uid+=1
  uid=self.players[i].commander_id if commander and self.players[i].commander_id else self.uid
  x=Piece(uid,kind,power,tough,tuple(traits),self.players[i].turns,commander=commander,token=token)
  x.card_types=set({'unit':('creature',),'gear':('artifact',),'mana_rock':('artifact',),
                    'part':('artifact',),'engine':('enchantment',),'stax':('enchantment',),
                    'fort':('enchantment',)}.get(kind,()))
  x.mana_value=modeled_mana_value(kind,traits,commander,token)
  x.mana_value_source='estimated'
  x.base_power=power;x.base_tough=tough;x.base_traits=tuple(traits)
  self.players[i].board.append(x)
  if commander:self.players[i].commander_id=x.uid
  self.note('develop',player=i,id=x.uid,kind=kind,power=power,traits=list(traits),commander=commander,token=token)
  return x
 def add_rock(self,i):
  x=self.add(i,'mana_rock')
  self.players[i].rocks+=1
  return x
 def sync_rocks(self,i,count):
  # The legacy pilot exposes a count. Reconcile it with individual opponent permanents.
  if count<0:raise ValueError('negative rock count')
  rocks=self.pieces(i,'mana_rock')
  for x in rocks[count:]:self.remove(x,'destroy','legacy_rock_sync',0)
  for _ in range(max(0,count-len(rocks))):self.add_rock(i)
 def attachments(self,x):
  i=self.owner(x)
  return [g for g in self.pieces(i,'gear') if g.attached_to==x.uid] if i is not None else []
 def refresh_equipped(self,x):
  gear=self.attachments(x)
  x.power=x.base_power+sum(g.power for g in gear)
  x.tough=x.base_tough+sum(g.tough for g in gear)
  x.traits=tuple(dict.fromkeys(x.base_traits+tuple(t for g in gear for t in g.traits)))
 def equip(self,i,g,x):
  if self.owner(g)!=i or self.owner(x)!=i or g.kind!='gear' or x.kind!='unit':return False
  old=next((u for u in self.units(i) if u.uid==g.attached_to),None)
  if not self.spend(i,2,'equip'):return False
  if hasattr(self,'before_ability_resolves') and self.before_ability_resolves(i,'equip'):return False
  g.attached_to=x.uid
  if old:self.refresh_equipped(old)
  self.refresh_equipped(x);self.note('equip',player=i,gear=g.uid,target=x.uid)
  return True
 def value(self,x):
  return x.power*.8+2*('flying' in x.traits)+2*('trample' in x.traits)+4*(x.kind=='engine')+4*(x.kind=='mana_rock')+4*(x.kind=='part')+2*(x.kind=='gear')+3*x.commander+2*(x.kind=='stax')+3*('attack_tax' in x.traits)
 def units(self,i=None):return self.pieces(i,'unit')
 def under_pressure(self,i):
  us=self.units(i);foes=[j for j in self.live() if j!=i]
  ourpower=sum(max(0,x.power) for x in us)
  board= self.players[i].turns>=5 and any(
   len(self.units(j))>=len(us)+3 and len(self.units(j))>=2*max(1,len(us))
   and sum(max(0,x.power) for x in self.units(j))>=max(ourpower+6,ourpower*2)
   for j in foes)
  lethal=False
  for j in foes:
   blockers=[b for b in us if not b.tapped];damage=0;commander_lethal=False
   for a in sorted(self.units(j),key=lambda x:-x.power):
    opts=[b for b in blockers if self.can_block(a,b)]
    bs=[max(opts,key=lambda x:x.tough)] if opts else []
    if bs:blockers.remove(bs[0])
    hit=self.projection(a,bs);damage+=hit
    commander_lethal|=a.commander and hit+self.players[i].cmd_damage[a.uid]>=21
   lethal|=damage>=self.players[i].life or commander_lethal
  visible=any(self.pieces(j,'part') for j in foes)
  return dict(immediate=bool(lethal or visible),combat=bool(lethal),visible_setup=bool(visible),board=bool(board),under_pressure=bool(lethal or visible or board))
 def threat(self,i):
  p=self.players[i]
  return (sum(self.value(x) for x in self.pieces(i)) +p.mana*.15+
          max(p.cmd_damage.values(),default=0)*.35)
 def can_spend(self,i,cost):return self.players[i].alive and self.players[i].mana>=cost
 def target_board_threat(self,i):
  # Only public board information. Bounded target bonuses preserve card priority.
  units=self.units(i)
  ready_power=sum(max(0,x.power) for x in units if not x.tapped)
  engines=sum(x.kind in ('engine','stax','part') for x in self.pieces(i))
  return (sum(self.value(x)+getattr(x,'priority',0) for x in self.pieces(i))
          +.35*ready_power+2*max(0,len(units)-2)+2*engines
          +.35*max(self.players[i].cmd_damage.values(),default=0))
 def target_score(self,i,x,threats=None):
  owner=self.owner(x)
  if owner is None or owner==i:return float('-inf')
  base=self.importance(x,i) if hasattr(self,'importance') else self.value(x)+getattr(x,'priority',0)
  if threats is None:threats={j:self.target_board_threat(j) for j in self.live() if j!=i}
  other=max((v for j,v in threats.items() if j!=owner),default=0)
  return base+min(4,max(0,(threats[owner]-other)/4))
 def choose_target(self,i,options):
  threats={j:self.target_board_threat(j) for j in self.live() if j!=i}
  return max(options,key=lambda x:self.target_score(i,x,threats))
 def spend(self,i,cost,why):
  if not self.can_spend(i,cost):return False
  self.players[i].mana-=cost;self.stats['mana_spent']+=cost
  self.note('mana',player=i,cost=cost,reason=why,left=self.players[i].mana);return True
 def stock(self,i,n,why):
  p=self.players[i]
  if p.stock<n:return False
  p.stock-=n;self.note('resource',player=i,spent=n,reason=why,left=p.stock);return True
 def remove(self,x,mode,cause,actor):
  i=self.owner(x)
  if i is None or x.phased:return False
  if mode=='destroy' and ('indestructible' in x.traits or x.shield=='indestructible'):return False
  if mode=='phase':
   if x.kind=='mana_rock':self.players[i].rocks=max(0,self.players[i].rocks-1)
   x.phased=True;self.note('phase',id=x.uid,owner=i);return True
  linked=x.attached_to if x.kind=='gear' else 0
  if x.kind=='unit':
   for g in self.attachments(x):g.attached_to=0
  self.players[i].board.remove(x)
  if linked:
   target=next((u for u in self.units(i) if u.uid==linked),None)
   if target:self.refresh_equipped(target)
  if x.kind=='mana_rock':self.players[i].rocks=max(0,self.players[i].rocks-1)
  if x.commander:self.players[i].first_lost=self.players[i].turns
  if mode=='bounce' and not x.commander:self.players[i].stock+=1 # returned card equivalent
  if x.kind=='unit':self.stats['loss_'+cause]+=1
  self.note('loss',id=x.uid,owner=i,actor=actor,kind=x.kind,mode=mode,cause=cause,token=x.token)
  self.refresh_modifiers()
  return True
 def remove_many(self,events):
  # Default behaviour remains sequential for pilots without batch triggers.
  return [self.remove(x,mode,cause,actor) for x,mode,cause,actor in events]
 def legal(self,x,mode,actor):
  owner=self.owner(x)
  return (owner is not None and not x.phased and
    not (x.shield=='shroud' or 'shroud' in x.traits) and
    not (owner!=actor and 'protection_colors' in x.traits) and
    not (owner!=actor and (x.shield=='hexproof' or 'hexproof' in x.traits)) and
    not (mode=='destroy' and ('indestructible' in x.traits or x.shield=='indestructible')))
 def answer(self,i,kind,why):
  p=self.players[i]
  if p.answers[kind]<=0 or not self.can_spend(i,COST[kind]):return False
  self.spend(i,COST[kind],kind);p.answers[kind]-=1;self.stats['used_'+kind]+=1
  self.note('answer',player=i,kind=kind,reason=why);return True
 def removal_spec(self,i):
  q=self.players[i].remove_specs
  return q[0] if q else ('any','exile')
 def removal_legal(self,i,x):
  scope,mode=self.removal_spec(i)
  return (scope=='any' or scope in x.card_types) and self.legal(x,mode,i)
 def combo_parts(self,i):return self.pieces(i,'part')
 def order_after(self,i):return [j for d in range(1,4) if (j:=(i+d)%4) in self.live()]
 def intercept(self,i,why,targets):
  # Counter only when preventing this action benefits the responding player.
  for j in self.order_after(i):
   harm=sum(self.value(x) for x in targets if self.owner(x)==j)
   benefit=sum(self.value(x) for x in targets if self.owner(x)!=j)
   worthwhile=harm>=5 and (why!='wipe' or harm>benefit/3)
   if worthwhile and self.players[j].answers['counter'] and self.can_spend(j,2):
    if self.answer(j,'counter',why):
     self.note('countered',player=i,by=j,kind=why);return True
  return False
 def counter_development(self,i,kind):
  if kind not in ('unit','engine','stax','fort','part','commander','ramp','spell'):return False
  for j in self.order_after(i):
   if not self.players[j].answers['counter']:continue
   if kind in ('part','stax','fort','commander') or (self.players[j].archetype in self.control_profiles and kind in ('unit','engine','spell')):
    if self.answer(j,'counter',kind):
     self.note('countered',player=i,by=j,kind=kind);return True
  return False
 def wipe_value(self,i,mode='destroy',others_only=False):
  targets=[x for x in self.units() if not others_only or self.owner(x)!=i]
  def affected(x):return mode!='destroy' or ('indestructible' not in x.traits and x.shield!='indestructible')
  own=sum(self.value(x) for x in targets if self.owner(x)==i and affected(x))
  other=sum(self.value(x) for x in targets if self.owner(x)!=i and affected(x))
  lethal=any(sum(x.power for x in self.units(j) if not x.tapped and x.entered<self.players[j].turns)>=self.players[i].life for j in self.live() if j!=i)
  return other/3-own+(8 if lethal else 0)
 def wipe(self,i,mode='destroy',others_only=False,force=False,paid_action=False,uncounterable=False):
  targets=[x for x in self.units() if not others_only or self.owner(x)!=i]
  def affected(x):return mode!='destroy' or ('indestructible' not in x.traits and x.shield!='indestructible')
  gain=self.wipe_value(i,mode,others_only)
  if not force and gain<4:
   self.note('hold_wipe',player=i,gain=round(gain,2));return False
  if paid_action:
   if not self.players[i].answers['wipe'] or not self.answer(i,'wipe','develop'):return False
  self.mode=mode
  if not uncounterable and self.intercept(i,'wipe',targets):return True
  for j in self.live():
   opts=[x for x in targets if self.owner(x)==j and affected(x)]
   if mode=='destroy' and opts and self.players[j].answers['protect'] and self.can_spend(j,1):
    best=max(opts,key=self.value)
    if self.value(best)>=6 and self.answer(j,'protect','wipe'):
     best.shield='indestructible';self.stats['protection']+=1
  self.remove_many([(x,mode,'own_wipe' if self.owner(x)==i else 'enemy_wipe',i)
                    for x in targets])
  self.note('wipe',player=i,mode=mode,others_only=others_only);return True
 def targeted(self,i,x,mode='exile'):
  if not self.legal(x,mode,i):return False
  if self.intercept(i,'removal',[x]):return False
  owner=self.owner(x)
  if self.players[owner].answers['protect'] and self.can_spend(owner,1) and self.value(x)>=5 and self.answer(owner,'protect','targeted'):
   x.shield='hexproof';self.note('protected',id=x.uid,owner=owner);return False
  return self.remove(x,mode,'removal',i)
 def ready(self,x):
  i=self.owner(x)
  return i is not None and not x.tapped and (x.entered<self.players[i].turns or 'haste' in x.traits)
 def protection_from(self,target,source):
  colors=set(source.traits)&{'white','blue','black','red','green'}
  return bool(colors and 'protection_colors' in target.traits or colors&{'black','green'} and 'protection_bg' in target.traits)
 def can_block(self,a,b):
  return ((not self.protection_from(a,b))
    and ('flying' not in a.traits or 'flying' in b.traits or 'reach' in b.traits)
    and ('spirit_only' not in a.traits or 'spirit' in b.traits)
    and ('spirit_only' not in b.traits or 'spirit' in a.traits))
 def attack_tax(self,defender):
  return 2*sum('attack_tax' in z.traits for z in self.pieces(defender))
 def attack_bonus(self,i,a,j,damage,assigned,blocks):return 0
 def combat_damage_amount(self,source,target,amount):
  if isinstance(target,Piece) and (self.protection_from(target,source) or
      (hasattr(self,'prevent_unit_damage') and self.prevent_unit_damage(target,source))):
   return 0
  return self.prevent_damage(source,target,amount) if hasattr(self,'prevent_damage') else amount
 def combat(self,i):return self._combat(i)
 def commander_price(self,i,base,generic_discount=0,coloured=0):
  return max(coloured,base+2*self.players[i].cmd_casts-generic_discount)
 def attack_willingness(self,i,x):return 100
 def projection(self,a,blockers):
  """Conservative player damage estimate. Never count blocked nontrample."""
  hits=2 if 'double' in a.traits else 1
  if not blockers:return max(0,a.power)*hits
  if 'trample' not in a.traits:return 0
  cost=sum(1 if 'deathtouch' in a.traits else max(0,b.tough-b.damage) for b in blockers)
  return max(0,a.power*hits-cost)
 def projected_kill(self,j,group,blocks):
  if self.damage_prevented(j):return False
  total=0
  for a in group:
   d=self.projection(a,blocks.get(a.uid,[]));total+=d
   if a.commander and d+self.players[j].cmd_damage[a.uid]>=21:return True
  return total>=self.players[j].life
 def attack_affordable(self,i,tax):
  return not tax or (self.canpay('{%d}'%tax) if i==0 and hasattr(self,'canpay') else self.can_spend(i,tax))
 def danger(self,j):
  # Only public resources. The seat, archetype and private line never affect this score.
  units=self.units(j)
  power=sum(max(0,x.power)*(1+int('double' in x.traits)) for x in units)
  return max(0,self.threat(j)+.5*power+sum(getattr(x,'priority',0)*.45 for x in units))
 def policy_attackers(self,i,candidates,foes,blocks_for):
  # Use a separate stream so an extra combat check never changes the next draw.
  if not candidates:return [],None
  ranked=sorted(candidates,key=lambda a:(self.projection(a,[]),self.value(a)),reverse=True)
  lethal=[]
  for j in foes:
   if self.damage_prevented(j):continue
   group=[]
   for a in ranked:
    if not self.attack_affordable(i,self.attack_tax(j)*(len(group)+1)):break
    group.append(a)
    if self.projected_kill(j,group,{}) and self.projected_kill(j,group,blocks_for(j,group)):
     lethal.append((self.danger(j),-len(group),j,list(group)));break
  if lethal:
   _,_,j,group=max(lethal)
   return group,j
  out=[]
  for a in candidates:
   chance=self.attack_willingness(i,a)
   if chance>=100:
    out.append(a);continue
   # Take a free attack when retaining this blocker has little defensive value.
   safe=any(not self.damage_prevented(j) and self.attack_affordable(i,self.attack_tax(j))
            and not any(not u.tapped and self.can_block(a,u) for u in self.units(j)) for j in foes)
   other=[x for x in self.units(i) if not x.tapped and x not in out and x!=a]
   incoming=max([sum(max(0,u.power) for u in self.units(j)) for j in foes] or [0])
   if safe and ('vigilance' in a.traits or (incoming<self.players[i].life and (other or incoming<=a.tough))):
    chance=max(chance,80)
   if random.Random(f"{self.seed}:{self.round}:{i}:{a.uid}:attack").randrange(100)<chance:out.append(a)
  return out,None
 def priority_target(self,i,x):
  if not self.legal(x,'exile',0):return False
  if self.players[i].turns<3 and not x.commander:return False
  return (x.power>=4 or x.commander and self.ready(x) or
          (self.players[0].life<=12 and self.ready(x)) or
          (self.ready(x) and sum(a.power for a in self.units(i) if self.ready(a))>=self.players[0].life))
 def _combat(self,i):
  if hasattr(self,'before_combat'):self.before_combat(i)
  foes=[j for j in self.live() if j!=i]
  attackers=[x for x in self.units(i) if self.ready(x) and x.power>0]
  if not foes or not attackers:return
  memo={}
  def blocks_for(j,group):
   key=(j,tuple(x.uid for x in group))
   if key in memo:return memo[key]
   available=[x for x in self.units(j) if not x.tapped];blocks={}
   for a in sorted(group,key=self.value,reverse=True):
    opts=[b for b in available if self.can_block(a,b)]
    if not opts:continue
    def trade(b):
     kills_a=(b.power>=a.tough or 'deathtouch' in b.traits and b.power>0) and 'indestructible' not in a.traits
     loses_b=(a.power>=b.tough or 'deathtouch' in a.traits and a.power>0) and 'indestructible' not in b.traits
     return self.value(a)*kills_a-self.value(b)*loses_b+a.power*.4
    b=max(opts,key=trade)
    can_double_kill=b.power+sum(q.power for q in available if q is not b and self.can_block(a,q))>=a.tough
    if trade(b)<0 and not self.projected_kill(j,group,blocks) and not (can_double_kill and self.value(a)>=8):continue
    group_blocks=[b];available.remove(b)
    # A second blocker may be worth committing when the first cannot kill.
    while available and sum(q.power for q in group_blocks)<a.tough and 'indestructible' not in a.traits:
     extra=[q for q in available if self.can_block(a,q)]
     if not extra:break
     q=max(extra,key=trade)
     if sum(v.power for v in group_blocks)+q.power<a.tough and a.power<sum(v.tough for v in group_blocks):break
     if self.value(a)<self.value(q)*.7 and sum(v.power for v in group_blocks)+q.power>=a.tough:break
     group_blocks.append(q);available.remove(q)
    blocks[a.uid]=group_blocks
   for a in group:
    if 'menace' in a.traits and len(blocks.get(a.uid,[]))<2:
     blocks.pop(a.uid,None)
   memo[key]=blocks
   return blocks
  attackers,focus=self.policy_attackers(i,attackers,foes,blocks_for)
  assigned={j:[] for j in foes}
  danger={j:self.danger(j) for j in foes}
  strongest=max(danger.values(),default=0)
  for a in sorted(attackers,key=self.value,reverse=True):
   choices=[]
   forced=getattr(self,'encore_targets',{}).get(a.uid)
   for j in foes:
    tax=sum(self.attack_tax(k)*len(v) for k,v in assigned.items())+self.attack_tax(j)
    if not self.attack_affordable(i,tax):continue
    if focus is not None and j!=focus and forced not in foes:continue
    if self.damage_prevented(j) and forced not in foes:continue
    if assigned[j] and self.projected_kill(j,assigned[j],blocks_for(j,assigned[j])) and forced not in foes:continue
    group=assigned[j]+[a];blocks=blocks_for(j,group)
    bs=blocks.get(a.uid,[])
    if bs:
     gain=sum(self.value(b) for b in bs if a.power>=b.tough or 'deathtouch' in a.traits)-self.value(a)*int(sum(b.power for b in bs)>=a.tough or any('deathtouch' in b.traits for b in bs))
    else:gain=0
    damage=self.projection(a,bs)
    lethal=focus==j or self.projected_kill(j,group,blocks)
    bonus=self.policy_bonus(i,j,a,bs,damage,lethal,forced in foes)
    if bonus is None:continue
    diversity=self.attack_bonus(i,a,j,damage,assigned[j],blocks)
    if not damage and gain<=0 and not lethal and forced not in foes:continue
    pressure=damage*1.5*danger[j]/max(10,strongest)
    choices.append((damage+pressure+gain*.8+(40-self.players[j].life)*.05+30*lethal+diversity+bonus,j))
   if not choices:
    continue
   best=max(v for v,j in choices)
   tied=[j for v,j in choices if abs(v-best)<1e-9]
   forced=getattr(self,'encore_targets',{}).get(a.uid)
   j=forced if forced in foes else self.r.choice(tied) if len(tied)>1 else tied[0]
   score=best
   if focus is not None or score>=1 or getattr(self,'forced_attack_for',None)==i or forced in foes:assigned[j].append(a)
  attacks=[(a,j) for j,group in assigned.items() for a in group]
  if not attacks:
   self.players[i].last_attack_targets=();return
  tax=sum(self.attack_tax(j) for a,j in attacks)
  if tax:
   paid=self.pay('{%d}'%tax,'attack_tax') if i==0 and hasattr(self,'pay') else self.spend(i,tax,'attack_tax')
   if not paid:return
  self.players[i].last_attack_targets=tuple(sorted({j for a,j in attacks}))
  for a,j in attacks:
   if 'vigilance' not in a.traits:a.tapped=True
  self.note('attack',player=i,assignments=[(a.uid,j) for a,j in attacks])
  if hasattr(self,'after_attackers'):self.after_attackers(i,attacks)
  self.equipment_income(i,attacks)
  # Each opponent can use one finite removal opportunity before blocks.
  for j in self.order_after(i):
   opts=[a for a,d in attacks if self.owner(a) is not None and self.removal_legal(j,a) and
         (self.value(a)>=7 or d==j and a.power>=self.players[j].life)]
   if opts and self.players[j].answers['remove'] and self.can_spend(j,2):
    a=max(opts,key=self.value)
    mode=self.removal_spec(j)[1]
    if j and hasattr(self,'respond_remove'):
     self.respond_remove(j,a,'combat')
    elif self.answer(j,'remove','combat'):
     if self.players[j].remove_specs:self.players[j].remove_specs.pop(0)
     self.targeted(j,a,mode)
  attacks=[(a,j) for a,j in attacks if self.owner(a) is not None and self.players[j].alive]
  if hasattr(self,'before_blockers'):self.before_blockers(i,attacks)
  attacks=[(a,j) for a,j in attacks if self.owner(a) is not None and self.players[j].alive]
  memo.clear()
  blocks={}
  for j in foes:
   if self.players[j].alive:blocks.update(blocks_for(j,[a for a,d in attacks if d==j]))
  self.note('blocks',player=i,blocks=[(a,b.uid) for a,bs in blocks.items() for b in bs])
  if hasattr(self,'measure_evasion'):self.measure_evasion(i,attacks,blocks,blocks_for)
  if hasattr(self,'after_blocks'):self.after_blocks(i,attacks,blocks)
  for step in (0,1):
   snapshot=self.before_damage_step(i,step) if hasattr(self,'before_damage_step') else None
   damage=Counter();dead_touch=set();life=Counter();hits=[]
   def strikes(x):return 'double' in x.traits or ('first' in x.traits if step==0 else 'first' not in x.traits)
   for a,j in attacks:
    if self.owner(a) is None or not self.players[j].alive:continue
    assigned=blocks.get(a.uid,[])
    present=[b for b in assigned if self.owner(b) is not None]
    if present:
     if strikes(a):
      remaining=max(0,a.power)
      ordered=sorted(present,key=lambda b:(max(0,b.tough-b.damage),-self.value(b)))
      for idx,b in enumerate(ordered):
       lethal=1 if 'deathtouch' in a.traits else max(0,b.tough-b.damage)
       d=min(remaining,lethal) if 'trample' in a.traits or idx<len(ordered)-1 else remaining
       dealt=self.combat_damage_amount(a,b,d)
       damage[b.uid]+=dealt;remaining-=d
       if dealt and 'deathtouch' in a.traits:dead_touch.add(b.uid)
       if 'lifelink' in a.traits:life[i]+=dealt
      if remaining and 'trample' in a.traits:hits.append((a,j,remaining))
     for b in present:
      if strikes(b):
       dealt=self.combat_damage_amount(b,a,b.power)
       damage[a.uid]+=dealt
       if dealt and 'deathtouch' in b.traits:dead_touch.add(a.uid)
       if 'lifelink' in b.traits:life[j]+=dealt
    elif strikes(a) and (not assigned or 'trample' in a.traits):hits.append((a,j,a.power))
   for x in self.units():
    x.damage+=damage[x.uid]
    if x.uid in dead_touch:x.damage=max(x.damage,x.tough)
   for a,j,d in hits:
    if self.damage_prevented(j):continue
    d=self.combat_damage_amount(a,self.players[j],d)
    self.players[j].life-=d
    if a.commander:self.players[j].cmd_damage[a.uid]+=d
    if 'lifelink' in a.traits:life[i]+=d
    self.stats['combat_damage']+=d
    self.note('damage',source=a.uid,player=j,amount=d,commander=a.commander,step=step)
   for j,n in life.items():
    if j==0 and hasattr(self,'gain_life'):self.gain_life(n,'lifelink')
    else:self.players[j].life+=n
   self.remove_many([(x,'destroy','combat',i) for x in self.units()
                     if x.damage>=x.tough and 'indestructible' not in x.traits
                     and x.shield!='indestructible'])
   self.check()
   if self.winner is not None:return
   if hasattr(self,'after_damage_step'):self.after_damage_step(i,hits,step,snapshot)
   self.check()
   if self.winner is not None:return
 def check(self):
  for p in self.players:
   if p.alive and (p.life<=0 or any(n>=21 for n in p.cmd_damage.values())):
    p.alive=False
    if self.first is None:self.first=self.round
    self.note('eliminated',player=p.seat,cause='commander_damage' if any(n>=21 for n in p.cmd_damage.values()) else 'life')
  if len(self.live())<=1 and self.winner is None:
   self.winner=self.live()[0] if self.live() else -1
   self.reason=('commander_damage' if any(n>=21 for p in self.players if not p.alive for n in p.cmd_damage.values()) else 'combat') if self.live() else 'simultaneous'
   self.note('win',player=self.winner,route=self.reason)
 def finish(self):
  for x in self.units():
   if x.uid in self.buff_effects:
    had_trample=self.buff_effects[x.uid];x.power-=2;x.tough-=2
    if not had_trample:x.traits=tuple(t for t in x.traits if t!='trample')
  self.buff_effects.clear()
  for p in self.players:
   for x in p.board:x.shield='';x.damage=0
 def summary(self):
  return dict(seed=self.seed,profiles=[p.archetype for p in self.players],winner=self.winner,
   reason=self.reason,round=self.round,first_elimination=self.first,stats=dict(self.stats))

