"""Reusable opponent strategy for preselected combo lines and finite drawn answers."""
import random
from core import Table

class Planned(Table):
 def setup(self):
  self.plans={i:self.make_plan(self.seed,i-1,self.players[i].archetype) for i in range(1,4)}
  self.pressure=random.Random(self.seed+14213).choice(list(self.pressure_rates))
  self.note('pressure',profile=self.pressure)
  for p in self.players[1:]:
   p.answers.clear();p.remove_specs.clear()
   p.extra_draws=0;p.grave_used=False;p.pending_body=None
   rng=random.Random(6011773*self.seed+31*(p.seat-1)+794)
   positions=rng.sample(range(1,100),10)
   rates=self.inclusion
   p.pool={n:pos for n,pos,ch in zip(['Swords','Path','Beast','Chaos','Trophy','Unmake','Gift','Act','Deluge','Rift'],positions,rates) if rng.random()<ch}
  self.focus=None;self.used_focus=False
 def begin_round(self):
  self.used_focus=False
  a,b,c=self.pressure_rates[self.pressure]
  v=random.Random(self.seed*10000+self.round*100).randrange(100) if self.round>1 else 100
  self.focus='remove' if v<a else 'wipe' if v<a+b else 'counter' if v<a+b+c else None
  for p in self.players[1:]:
   p.answers.clear()
   if self.focus and self.available(p.seat):p.answers[self.focus]=1
 def available(self,i):
  return any(x<=7+self.players[i].turns+self.players[i].extra_draws for x in self.plans[i]['slots'])
 def answer(self,i,kind,why):
  if not i:return super().answer(i,kind,why)
  p=self.players[i]
  if not self.available(i) or self.focus!=kind or not p.answers[kind]:return False
  cost=(5 if kind=='wipe' else 2)+self.tax()
  if not self.spend(i,cost,kind):return False
  self.note('answer',player=i,kind=kind,reason=why)
  self.consume(i)
  return True
 def consume(self,i):
  slots=self.plans[i]['slots'];slots.remove(min(slots))
  self.focus=None;self.used_focus=True
  for p in self.players[1:]:p.answers.clear()
 def tax(self):return 0
 def blocked(self,line):
  return any(self.owner(x)==0 and line in getattr(x,'blocks',()) for x in self.pieces())
 def check_hate(self,i,kind):return False
 def roll(self,i,event):
  return random.Random(self.seed*100000+self.players[i].turns*1000+i*100+event).random()
 def reset_combo(self,i,reason):
  q=self.plans[i]
  q.update(enabled=False,done=False,combo_age=0,combo_checked=self.players[i].turns)
  q.pop('piece',None)
  self.note('combo_reset',player=i,reason=reason)
 def start(self,i):
  self._start(i)
  q=self.plans[i];p=self.players[i]
  if 'piece' in q and not any(x.uid==q['piece'] for x in p.board):
   self.reset_combo(i,'piece_lost')
  if not q.get('intent',q['enabled']) or q['enabled'] or p.turns<q['start']:return
  if q.get('combo_checked')==p.turns:return
  q['combo_checked']=p.turns
  age=q.get('combo_age',0)
  chance=min(self.combo_cap,self.combo_base+age*self.combo_growth)
  ready=self.roll(i,91)<chance
  self.note('combo_readiness',player=i,chance=chance,ready=ready,age=age)
  q['combo_age']=age+1
  if ready:q['enabled']=True
 def _start(self,i):
  self.active=i;p=self.players[i];p.turns+=1
  for x in p.board:x.tapped=False;x.phased=False
  p.rocks=len(self.pieces(i,'mana_rock'))
  p.lands=min(8,p.lands+1);p.mana=p.lands+p.rocks
  p.extra_draws+=sum(getattr(x,'name','')!='Assault' for x in self.pieces(i,'engine'))
  if self.focus and self.available(i):p.answers[self.focus]=1
  self.note('start',player=i,mana=p.mana)
 def background(self,i):
  p=self.players[i];t=p.turns;q=self.plans[i];kind=p.archetype
  if t<2:return
  reserve=q['enabled'] and q['line']=='commander' and not q['done']
  if t>=3 and not reserve and not self.blocked('commander') and not any(x.commander for x in p.board):
   price=self.commander_price(i,4 if kind=='control' else 3)
   if self.spend(i,price,'commander'):
    p.cmd_casts+=1
    if not self.counter_development(i,'commander'):
     x=self.add(i,'unit',2 if kind=='control' else 3,4 if kind=='control' else 3,('vigilance','white','blue','black') if kind=='control' else (),commander=True)
     x.mana_value=4 if kind=='control' else 3
     if kind=='control':x.name='Y’shtola, Night’s Blessed'
  rockrate=self.ramp_rates[kind]
  if p.rocks<self.rock_caps[kind] and self.roll(i,12)<rockrate and self.spend(i,2+self.tax(),'ramp'):
   if not self.counter_development(i,'spell'):self.add_rock(i)
  if t>=3 and not p.grave_used and self.roll(i,13)<self.grave_rates[kind] and not self.blocked('grave_target') and self.spend(i,2+self.tax(),'reanimate'):
   p.grave_used=True
   if not self.blocked('reanimate') and not self.counter_development(i,'spell'):
    x=self.add(i,'unit',4,4);x.mana_value=4;self.note('reanimated',player=i)
  # One body roll per turn. Unlike native, this consumes unspent mana.
  a,b,c,_=self.profiles[kind][4];n=random.Random(self.seed*10000+t*100+19+i).randrange(100)
  if n<a+b+c and not getattr(p,'pending_body',None):
   p.pending_body=(2 if n<a+b else 4,('flying',) if a<=n<a+b else ())
  if getattr(p,'pending_body',None):
   size,traits=p.pending_body
   if self.spend(i,size,'unit'):
    p.pending_body=None
    if not self.counter_development(i,'unit'):
     x=self.add(i,'unit',size,size,traits);x.mana_value=size
   else:self.note('body_unaffordable',player=i,cost=size)
  if self.roll(i,14)<self.spell_rates[kind]:
   self.spend(i,1+self.tax(),'routine')
  if t>=3 and not self.pieces(i,'engine') and self.roll(i,73)<self.engine_rates[kind]:
   if self.spend(i,3+self.tax(),'engine') and not self.counter_development(i,'engine'):self.add(i,'engine')
 def contest(self,i,line,permanent):
  for j in self.order_after(i):
   kind='remove' if permanent else 'counter'
   if j==0:
    if not self.answer(0,kind,'combo'):continue
   else:
    if not self.available(j):continue
    a=self.plans[j];n=min(a['slots'])
    roll=random.Random(930000000+self.seed*400+(j-1)*100+n).randrange(100)
    threshold=self.stack_rates[a['kind']]
    if permanent:
     if roll<threshold or (line=='artifact' and roll<threshold+(100-threshold)*.6):continue
    elif roll>=threshold:continue
    if not self.spend(j,(1 if permanent else 2)+self.tax(),'stop_combo'):continue
    a['slots'].remove(n)
    if not self.available(j):self.players[j].answers.clear()
   self.note('combo_stopped',player=i,by=j,mode=kind)
   return True
  return False
 def attempt(self,i):
  self._attempt(i)
  if self.plans[i]['done'] and self.winner is None:
   self.reset_combo(i,'disrupted')
 def _attempt(self,i):
  q=self.plans[i];p=self.players[i];line=q['line']
  if not q['enabled'] or q['done'] or p.turns<q['start']:return
  def delay(reason):self.note('combo_delayed',player=i,line=line,reason=reason)
  if 'piece' in q and not any(x.uid==q['piece'] for x in p.board):
   q['done']=True;self.note('combo_stopped',player=i,mode='piece_lost');return
  if any(self.owner(x)!=i and (not x.traits or line in x.traits) for x in self.pieces(kind='stax')):
   return delay('stax')
  if 'piece' not in q:
   cost=dict(commander=4,reanimate=2,grave=3,free=0,tap=3,artifact=3,spell=6,ability=3)[line]
   if not self.spend(i,cost,'combo'):return delay('mana')
   self.note('combo_attempt',player=i,line=line)
   if line!='ability' and self.contest(i,line,False):
    q['done']=True;return
   if line in ('tap','artifact'):
    x=self.add(i,'unit',1,1,('haste',)) if line=='tap' else self.add(i,'part')
    x.mana_value=3
    q['piece']=x.uid
    if self.contest(i,line,True):
     q['done']=True;self.remove(x,'exile','combo_response',self.log[-1]['by']);return
    if line=='artifact':return delay('setup')
  if 'piece' in q:
   x=next(x for x in p.board if x.uid==q['piece'])
   if x.tapped or x.phased:return delay('unavailable')
   if not self.spend(i,1,'activation'):return delay('activation')
  q['done']=True;self.winner=i;self.reason='combo';self.note('win',player=i,route='combo')
 def importance(self,x,i):
  q=self.plans[i]
  if q['enabled'] and not q['done'] and q['line'] in getattr(x,'blocks',()):return 20
  return self.value(x)+getattr(x,'priority',0)
 def named_wipe(self,i):
  p=self.players[i]
  if not self.available(i) or not any(len(self.units(j))>=3 for j in self.live() if j!=i):return False
  # A drawn named answer consumes a finite answer slot. One pressure event per round.
  if self.used_focus:return False
  for name,pos in list(p.pool.items()):
   if pos>7+p.turns+p.extra_draws:continue
   if name=='Rift':cost,mode=7,'bounce'
   elif name=='Act':cost,mode=max(1,9-len(self.units())),'destroy'
   elif name=='Deluge' and p.life>=2:cost,mode=3,'minus'
   else:continue
   if self.check_hate(i,name):continue
   if not self.can_spend(i,cost+self.tax()):continue
   others=name=='Rift'
   if self.wipe_value(i,mode,others)<4:continue
   self.spend(i,cost+self.tax(),'wipe');self.consume(i);del p.pool[name]
   self.note('named',name=name,player=i)
   if name=='Deluge':
    x=min(p.life-1,max(u.tough for u in self.units() if self.owner(u)!=i));p.life-=x
    targets=[u for u in self.units() if u.tough<=x]
    self.mode=mode
    if not self.intercept(i,'wipe',targets):
     for u in targets:self.remove(u,mode,'wipe',i)
     self.note('wipe',player=i,mode=mode)
   else:self.wipe(i,mode,others,force=True)
   return True
  return False
 def compensation(self,j,name,x):
  p=self.players[j]
  if name=='Swords':p.life+=max(0,x.power)
  if name in ('Path','Trophy'):p.lands+=1
  if name in ('Beast','Gift'):self.add(j,'unit',3,3,token=True)
 def spot_action(self,i,x):
  p=self.players[i];j=self.owner(x)
  options={'Swords':(1,'exile'),'Path':(1,'exile'),'Gift':(3,'destroy'),'Beast':(3,'destroy'),'Trophy':(2,'destroy'),'Unmake':(3,'exile'),'Rift':(2,'bounce')}
  choices=[]
  for name,pos in p.pool.items():
   if name not in options or pos>7+p.turns+p.extra_draws:continue
   if name in ('Swords','Path','Unmake') and 'creature' not in x.card_types or name=='Unmake' and p.life<=3:continue
   price,mode=options[name]
   if self.legal(x,mode,i) and self.can_spend(i,price+self.tax()):choices.append((pos,name,price,mode))
  if choices:_,name,cost,mode=min(choices)
  else:name,cost,mode=None,2,self.r.choices(['destroy','exile','bounce'],[55,30,15])[0]
  if not self.legal(x,mode,i) or not self.spend(i,cost+self.tax(),'remove'):return False
  self.consume(i)
  if name:
   del p.pool[name];self.note('named',name=name,player=i)
   if name=='Unmake':p.life-=3
  if self.targeted(i,x,mode):self.compensation(j,name,x)
  return True
 def finisher(self,i):
  p=self.players[i]
  if p.archetype not in self.finishers or p.buff_used:return
  p.buff_seen=p.buff_seen or self.roll(i,88)<self.finishers[p.archetype][0]
  available=[x for x in self.units(i) if Table.ready(self,x)]
  if not p.buff_seen or len(available)<3 or not self.spend(i,5+self.tax(),'board_buff'):return
  p.buff_used=True
  self.note('finisher_cast',player=i)
  if self.counter_development(i,'spell'):return
  bonus=len(self.units(i)) if self.finishers[p.archetype][1]=='wide' else max(x.power for x in self.units(i))
  self.boosts=[(x,x.power,x.tough,x.traits) for x in self.units(i)]
  for x,*_ in self.boosts:
   x.power+=bonus;x.tough+=bonus
   if 'trample' not in x.traits:x.traits+=('trample',)
  self.note('finisher_resolved',player=i,bonus=bonus)
 def finish(self):
  for x,a,b,c in getattr(self,'boosts',[]):x.power=a;x.tough=b;x.traits=c
  self.boosts=[]
  super().finish()
 def develop(self,i):
  p=self.players[i]
  if p.turns>=2 and not self.named_wipe(i) and not self.used_focus and self.available(i):
   opts=[x for x in self.pieces() if self.owner(x)!=i and self.legal(x,'exile',i)]
   if opts:
    threshold=4 if self.focus=='remove' else 10
    threats=[x for x in opts if self.importance(x,i)>=threshold]
    if threats:self.spot_action(i,self.choose_target(i,threats))
   if self.focus=='wipe' and p.answers['wipe']:self.wipe(i,self.r.choice(['destroy','exile']),paid_action=True)
  self.attempt(i)
  if self.winner is None:
   self.finisher(i)
   self.background(i)
 def attack_willingness(self,i,x):
  if not i or getattr(self,'boosts',[]):return 100
  return self.profiles[self.players[i].archetype][4][-1]
