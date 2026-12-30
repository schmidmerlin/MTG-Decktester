import json,sys

from pathlib import Path
from projects.zurgo.sideboard_rules import SideboardB4, BLUE_COUNTERS
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.playable_adapter import b4,run_table

WATCH={'Deflecting Swat','Untimely Malfunction','Pyroblast','Red Elemental Blast'}
class CasePilot(SideboardB4):
 def __init__(self,*a,**kw):
  self.cases=[]
  super().__init__(*a,**kw)
 def held(self):
  return [self.cards[k]['name'] for k in self.hand if self.cards[k]['name'] in WATCH]
 def snap(self):
  return dict(turn=self.players[0].turns,round=getattr(self,'round',None),
   phase=getattr(self,'phase',None),hand=self.held(),mana=self.players[0].mana,
   red_available=self.mana_plan('{R}') is not None,life=self.players[0].life,
   board=[dict(uid=x.uid,name=self.name(x) or x.kind,owner=self.owner(x),power=x.power,
    tapped=x.tapped,token=x.token,commander=x.commander,
    attacking=x.uid in self.attacking) for p in self.players for x in p.board if not x.phased],
   opponent_life=[p.life for p in self.players[1:] if p.alive])
 def targeted(self,i,x,mode='exile'):
  item=None
  if i and self.owner(x)==0 and set(self.held()) & {'Deflecting Swat','Untimely Malfunction'}:
   item=dict(kind='incoming_target',target=self.name(x),value=self.value(x),
    commander=x.commander,mode=mode,context=self.snap())
   self.cases.append(item)
  result=super().targeted(i,x,mode)
  if item is not None:
   item.update(incoming_resolved=result,target_still_present=self.owner(x)==0)
  return result
 def before_blockers(self,i,attacks):
  if i==0 and 'Untimely Malfunction' in self.held():
   opts=[]
   for b in self.units():
    if b.tapped or not self.legal(b,'exile',0):continue
    match=[self.name(a) or a.kind for a,j in attacks
      if self.owner(a)==0 and self.owner(b)==j and self.can_block(a,b)]
    if match:opts.append(dict(blocker=self.name(b) or b.kind,owner=self.owner(b),blocks=match))
   self.cases.append(dict(kind='before_blockers',context=self.snap(),legal_blockers=opts))
  return super().before_blockers(i,attacks)
 def respond_to_abstract_counter(self,caster):
  if caster==0 and set(self.held()) & {'Pyroblast','Red Elemental Blast'}:
   self.cases.append(dict(kind='counter_response',spell=getattr(self,'last_counter_name',None),
    known_blue=getattr(self,'last_counter_name',None) in BLUE_COUNTERS,context=self.snap()))
  return super().respond_to_abstract_counter(caster)
 def cast_action(self,key,**kw):
  n=self.cards.get(key,{}).get('name')
  item=None
  if n in WATCH:
   target=kw.get('target');targets=kw.get('targets',())
   item=dict(kind='cast_choice',card=n,mode=kw.get('mode'),
    target=getattr(target,'name',None) or (self.name(target) if hasattr(target,'uid') else str(target) if target is not None else None),
    targets=[self.name(t) or t.kind for t in targets],context=self.snap())
   self.cases.append(item)
  result=super().cast_action(key,**kw)
  if item is not None:item['resolved_cast']=result
  return result

data,zones=submitted();data.update(load_pool()[3])
base=json.loads((Path(__file__).resolve().parents[2]/'projects/zurgo/experiments/b4-36-sequential/list.json').read_text())['maindeck']
jobs=[('Reference',5),('Reference',13),('Reference',17),('Pyroblast',3),('Pyroblast',32),('Red Elemental Blast',3),('Red Elemental Blast',32),('Reference',36),('Reference',37)]
out=[]
for label,i in jobs:
 seed=5400000000+i
 deck=[label if x=='Dolmen Gate' and label!='Reference' else x for x in base]
 cfg=b4.High.default_config();cfg.limit=30
 pod=[b4.plan(seed,j)['kind'] for j in range(3)]
 t=CasePilot(['pilot',*pod],seed,cfg);t.setup();t.prepare_sideboard(data,zones['Commander']+deck)
 result=run_table(t,'B4',i%4,30,fixture='focused-case-review')
 out.append(dict(variant=label,seed=seed,outcome=result['outcome'],decisions=t.cases,events=result['events']))
Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/zurgo-case-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for r in out:
 print(r['variant'],r['seed'],r['outcome'],[(d['kind'],d.get('card'),d.get('target'),d.get('spell'),d.get('mode'),d['context']['red_available']) for d in r['decisions']])
