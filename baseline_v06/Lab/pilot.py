"""Reference pilot for explicit, abstract card records. Replace this module for full card implementations."""
import random,json
from collections import Counter
from core import COST
REACTIONS=('counter','remove','protect')
KINDS=REACTIONS+('land','unit','engine','ramp','draw','stax','wipe')
TRAITS={'trample','flying','haste','reach','vigilance','indestructible','hexproof','double','first','lifelink','deathtouch'}
def load(path):
 with open(path,encoding="utf8") as f:d=json.load(f)
 cards={}
 for group in [d['commander']]+d['cards']:
  k=group['kind'];n=group['name'];cost=group.get('cost',0)
  if k not in KINDS or not isinstance(cost,int) or cost<0 or (k in COST and cost!=COST[k]) or (k=='land' and cost):raise ValueError(group)
  if set(group)-{'kind','cost','name','count','power','tough','traits','types'}:raise ValueError(group)
  if 'types' in group and (not group['types'] or set(group['types'])-{'creature','artifact','enchantment','land','planeswalker','battle'}):raise ValueError(group)
  if k=='unit' and (group['tough']<1 or group['power']<0 or set(group.get('traits',[]))-TRAITS):raise ValueError(group)
  if k!='unit' and any(v in group for v in ('traits','power','tough')):raise ValueError(group)
  for j in range(group.get('count',1)):
   key=n+'#'+str(j+1)
   if key in cards:raise ValueError(key)
   cards[key]=dict(group,cost=cost)
 if len(cards)!=100 or d['commander']['kind']!='unit' or d['commander'].get('count',1)!=1:raise ValueError('Need one commander and 99 slots')
 return cards

class Pilot:
 def note(self,event,**kw):
  kw.setdefault('step',getattr(self,'phase','setup'))
  super().note(event,**kw)
 def combat(self,i):
  self.phase='combat'
  return super().combat(i)
 def prepare(self,cards):
  self.cards=cards;self.cmd=next(iter(cards));self.hand=[];self.ids={}
  self.library=list(cards)[1:];self.mulls=0
  r=random.Random(800000000+self.seed)
  while True:
   r.shuffle(self.library);h=self.library[-7:]
   if self.mulls>=4 or 2<=sum(cards[k]['kind']=='land' for k in h)<=4:break
   self.mulls+=1
  del self.library[-7:]
  for _ in range(max(0,self.mulls-1)):
   land=sum(cards[k]['kind']=='land' for k in h)>3
   k=max(h,key=lambda k:((cards[k]['kind']=='land')==land,cards[k]['cost']))
   h.remove(k);self.library.insert(0,k)
  for k in h:self.receive(k,'opening')
 def receive(self,k,source):
  self.hand.append(k);self.note('access',card=k,source=source)
  kind=self.cards[k]['kind']
  if kind in REACTIONS:self.players[0].answers[kind]+=1
 def draw(self,source):
  if self.library:self.receive(self.library.pop(),source)
  else:
   self.players[0].alive=False;self.note('eliminated',player=0,cause='empty_library');self.check()
 def remove(self,x,mode,cause,actor):
  key=self.ids.get(x.uid)
  ok=super().remove(x,mode,cause,actor)
  if ok and key and key!=self.cmd and mode=='bounce':self.receive(key,'bounce')
  return ok
 def answer(self,i,kind,why):
  if i:return super().answer(i,kind,why)
  key=next((k for k in self.hand if self.cards[k]['kind']==kind),None)
  if not key or not super().answer(i,kind,why):return False
  self.hand.remove(key);self.note('cast',card=key,cost=COST[kind],reason=why)
  self.note('reaction_paid',card=key,kind=kind)
  return True
 def intercept(self,i,why,targets):
  if i and any(self.owner(x)==0 for x in targets):
   p=self.players[0]
   self.note('response_window',reason=why,targets=[x.uid for x in targets],
             affordable={k:p.answers[k] if p.mana>=COST[k] else 0 for k in ('protect','counter')})
  return super().intercept(i,why,targets)
 def own_turn(self):
  self.active=0;p=self.players[0];p.turns+=1
  for x in p.board:x.tapped=False;x.phased=False
  p.mana=p.lands+p.rocks
  self.draw('turn')
  for x in self.pieces(0,'engine'):
   if p.alive:self.draw('engine:'+str(x.uid))
  if not p.alive:return
  land=next((k for k in self.hand if self.cards[k]['kind']=='land'),None)
  if land:
   self.hand.remove(land);p.lands+=1;p.mana+=1;self.note('land',card=land)
  while p.alive and self.winner is None:
   choices=[];cmd=not any(x.commander for x in p.board)
   for k in self.hand+([self.cmd] if cmd else []):
    c=self.cards[k];kind=c['kind'];cost=self.commander_price(0,c['cost']) if k==self.cmd else c['cost']
    if kind in REACTIONS or kind=='land' or cost>p.mana:continue
    if kind=='wipe' and self.wipe_value(0)<4:continue
    if k==self.cmd:self.note('commander_available',cost=cost,mana=p.mana)
    score={'wipe':12,'ramp':8 if p.lands+p.rocks<6 else 1,'engine':7,'stax':6,'unit':3+c.get('power',0),'draw':5}[kind]
    if p.answers['counter'] and p.mana-cost<2<=p.mana:score-=2
    choices.append((score,k,cost))
   if not choices:break
   _,k,cost=max(choices);c=self.cards[k];kind=c['kind']
   self.spend(0,cost,kind)
   if k==self.cmd:p.cmd_casts+=1
   else:self.hand.remove(k)
   self.note('cast',card=k,cost=cost)
   if kind=='wipe':
    before=len(self.log);self.wipe(0,force=True)
    self.note('resolution',card=k,success=any(e['event']=='wipe' for e in self.log[before:]));continue
   countered=self.counter_development(0,'commander' if k==self.cmd else 'spell' if kind=='draw' else kind)
   self.note('resolution',card=k,success=not countered)
   if countered:continue
   if kind=='draw':
    self.draw(k)
    if p.alive:self.draw(k)
   elif kind=='ramp':
    x=self.add_rock(0)
    self.ids[x.uid]=k;self.note('permanent',card=k,id=x.uid)
   else:
    x=self.add(0,kind,c.get('power',0),c.get('tough',0),c.get('traits',()),k==self.cmd)
    if 'types' in c:x.card_types=set(c['types'])
    self.ids[x.uid]=k;self.note('permanent',card=k,id=x.uid)
  if p.alive and self.winner is None:self.combat(0)
  while len(self.hand)>7:
   k=max(self.hand,key=lambda k:(self.cards[k]['kind']=='land',self.cards[k]['cost']))
   self.hand.remove(k);kind=self.cards[k]['kind']
   if kind in REACTIONS:p.answers[kind]-=1
   self.note('discard',card=k)
