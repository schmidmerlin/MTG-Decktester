"""Aurelia opponent strategy. Real engine dependencies over abstract supporting creatures."""
import random
class CombatBlueprint:
 def setup(self):
  super().setup()
  for i,q in self.plans.items():
   if q['kind']!='board':continue
   q.update(intent=False,enabled=False)
   positions=random.Random(self.seed*701+i).sample(range(1,100),3)
   q['combat_cards']=dict(zip(('Assault','Sword','Will'),positions))
   q['combat_used']=set()
 def start(self,i):
  super().start(i)
  if self.players[i].archetype=='board':
   p=self.players[i];p.combat_sources=[['W' if n%2==0 else 'R',False] for n in range(p.lands)]
 def spend(self,i,cost,why):
  if self.players[i].archetype!='board' or not hasattr(self.players[i],'combat_sources'):return super().spend(i,cost,why)
  p=self.players[i]
  required={'Aurelia':'WWRR','combat_Assault':'R','Will':'W','Assault_activation':'RR'}.get(why,'')
  chosen=[]
  for c in required:
   opts=[n for n,(color,tap) in enumerate(p.combat_sources) if not tap and n not in chosen and color==c]
   if not opts:return False
   chosen.append(opts[0])
  opts=[n for n,(_,tap) in enumerate(p.combat_sources) if not tap and n not in chosen]
  if len(opts)<cost-len(chosen):return False
  chosen+=opts[:cost-len(chosen)]
  if not super().spend(i,cost,why):return False
  for n in chosen:p.combat_sources[n][1]=True
  return True
 def combat_card(self,i,name):
  q=self.plans[i]
  return name not in q['combat_used'] and q['combat_cards'][name]<=7+self.players[i].turns+self.players[i].extra_draws
 def named(self,i,name):
  return next((x for x in self.pieces(i) if getattr(x,'name','')==name),None)
 def remove(self,x,mode,cause,actor):
  i=self.owner(x);name=getattr(x,'name','')
  ok=super().remove(x,mode,cause,actor)
  if ok and name in ('Sword','Assault'):
   self.note('engine_interrupted',player=i,name=name,mode=mode)
   if mode=='bounce':self.plans[i]['combat_used'].discard(name)
  return ok
 def contest_blueprint(self,i,name,kind):
  self.blueprint_spell=name
  try:return self.counter_development(i,kind)
  finally:self.blueprint_spell=None
 def cast_engine(self,i,name,cost,kind):
  if not self.combat_card(i,name) or not self.spend(i,cost+self.tax(),'combat_'+name):return False
  self.plans[i]['combat_used'].add(name)
  if self.contest_blueprint(i,name,'spell'):return False
  x=self.add(i,kind,2 if name=='Sword' else 0,2 if name=='Sword' else 0,('protection_bg',) if name=='Sword' else ());x.name=name;x.card_types={'artifact' if name=='Sword' else 'enchantment'}
  x.mana_value=cost  # printed model cost, excluding tax
  self.note('combat_engine',player=i,name=name,id=x.uid)
  return True
 def background(self,i):
  if self.players[i].archetype!='board':return super().background(i)
  p=self.players[i]
  if p.turns<2:return
  # Supporting board uses the inherited body distribution, one roll per turn.
  r=random.Random(self.seed*10000+p.turns*100+19+i).randrange(100)
  if r<65 and not p.pending_body:p.pending_body=(2 if r<55 else 4,('flying',) if 40<=r<55 else ())
  # Cast commander once it can multiply meaningful combat pressure.
  if not any(x.commander for x in self.units(i)) and len(self.units(i))>=2 and not self.blocked('commander'):
   if self.spend(i,self.commander_price(i,6),'Aurelia'):
    p.cmd_casts+=1
    if not self.contest_blueprint(i,'Aurelia','commander'):
     x=self.add(i,'unit',3,4,('flying','haste','vigilance','red','white'),True);x.name='Aurelia';x.mana_value=6
  reserve=4+self.tax() if self.combat_card(i,'Will') and sum(x.power for x in self.units(i) if self.ready(x))>=10 else 0
  if p.pending_body and p.mana-p.pending_body[0]>=reserve:
   size,traits=p.pending_body
   if self.spend(i,size,'unit'):
    p.pending_body=None
    if not self.counter_development(i,'unit'):
     x=self.add(i,'unit',size,size,traits);x.mana_value=size
  if len(self.units(i))>=2:
   for name,kind in [('Sword','gear'),('Assault','engine')]:
    if not self.named(i,name):self.cast_engine(i,name,3,kind)
  sword=self.named(i,'Sword')
  ready=[x for x in self.units(i) if self.ready(x)]
  if sword and ready and not any(x.uid==sword.attached_to for x in ready):
   x=max(ready,key=lambda u:('flying' in u.traits,u.power))
   if self.equip(i,sword,x):
    self.note('combat_equip',player=i,target=x.uid)
 def finisher(self,i):
  if self.players[i].archetype=='board':return
  return super().finisher(i)
 def attack_willingness(self,i,x):
  if i and self.players[i].archetype=='board':return 100
  return super().attack_willingness(i,x)
 def after_attackers(self,i,attacks):
  parent=getattr(super(),'after_attackers',None)
  if parent:parent(i,attacks)
  if self.players[i].archetype!='board':return
  if not self.aurelia_triggered and any(a.commander for a,j in attacks):
   self.aurelia_triggered=True;self.extra_combat+=1
   for x in self.units(i):x.tapped=False
   self.note('aurelia_trigger',player=i)
 def combat(self,i):
  if self.players[i].archetype!='board':return super().combat(i)
  p=self.players[i];self.aurelia_triggered=False;self.extra_combat=0
  boost=[]
  if sum(x.power for x in self.units(i) if self.ready(x))>=10 and self.combat_card(i,'Will') and self.spend(i,4+self.tax(),'Will'):
   self.plans[i]['combat_used'].add('Will')
   if not self.contest_blueprint(i,'Will','spell'):
    commander=any(x.commander for x in self.units(i))
    for x in self.units(i):
     boost.append((x,x.traits));x.traits+=('flying','vigilance','double')
     if commander:x.traits+=('lifelink','indestructible','protection_colors')
    self.note('combat_finisher',player=i,name='Will',both=commander)
  for phase in range(30):
   start=len(self.log);super().combat(i)
   sword=self.named(i,'Sword')
   if sword:
    connections={e['player'] for e in self.log[start:] if e['event']=='damage' and e['source']==sword.attached_to and e['amount']>0}
    if connections:
     # Untapping replenishes land sources. Count once per damage step.
     steps={e['step'] for e in self.log[start:] if e['event']=='damage' and e['source']==sword.attached_to and e['amount']>0}
     p.mana=p.lands
     if hasattr(p,'combat_sources'):
      for source in p.combat_sources:source[1]=False
     self.note('sword_connection',player=i,steps=len(steps))
     for j,step in {(e['player'],e['step']) for e in self.log[start:] if e['event']=='damage' and e['source']==sword.attached_to and e['amount']>0}:
      if j==0 and hasattr(self,'g') and self.g.hand:
       n=min(self.g.hand,key=self.g.priority);self.g.hand.remove(n);self.note('discard',player=0,card=n,source='Sword')
      elif j:self.players[j].stock=max(0,self.players[j].stock-1)
   if self.winner is not None:break
   if self.extra_combat:
    self.extra_combat-=1;continue
   # Additional combat alone does not create a main phase. Aurelia's extra
   # resolves first, then the postcombat main phase can activate Assault.
   if not self.named(i,'Assault') or not self.units(i) or not self.spend(i,5,'Assault_activation'):break
   for x in self.units(i):x.tapped=False
   self.note('extra_combat',player=i,source='Assault')
  else:
   raise RuntimeError('Combat phase safety limit reached')
  for x,traits in boost:x.traits=traits
