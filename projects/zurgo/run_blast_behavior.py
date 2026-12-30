import json,sys
from pathlib import Path
from projects.zurgo.sideboard_rules import SideboardB3,SideboardB4
from projects.zurgo.analysis_logging import AnalysisPilot
from projects.zurgo.review_adapter import submitted
from projects.zurgo.sideboard_preflight import load_pool
from projects.zurgo.playable_adapter import b3,b4,run_table
class Probe(AnalysisPilot):
 def resolve_opponent_blast(self,card):
  piece=next((x for x in self.pieces() if getattr(x,'opponent_card',None) is card),None)
  self.analysis_record('blast_target',target=card.name,colors=sorted(card.colors),zone=card.zone,
   kind=piece.kind if piece else None,value=self.value(piece) if piece else None,owner=card.owner)
  return super().resolve_opponent_blast(card)

 def cast_action(self,key,**kw):
  name=self.cards.get(key,{}).get('name')
  if name in ('Pyroblast','Red Elemental Blast'):
   target=kw.get('target')
   options=self.spell_candidates(name)
   self.analysis_record('blast_decision',card=key,target=getattr(target,'name',None),
    candidates=[dict(name=c.name,zone=c.zone,colors=sorted(c.colors)) for c in options],
    mana=self.players[0].mana,phase=self.phase)
  result=super().cast_action(key,**kw)
  if name in ('Pyroblast','Red Elemental Blast'):
   self.analysis_record('blast_result',card=key,success=result,target=getattr(kw.get('target'),'name',None),zone=getattr(kw.get('target'),'zone',None))
  return result
class T3(Probe,SideboardB3): pass
class T4(Probe,SideboardB4): pass
data,zones=submitted();data.update(load_pool()[3])
base=json.loads(Path('projects/zurgo/experiments/b4-36-sequential/list.json').read_text())['maindeck']
import argparse
parser=argparse.ArgumentParser(description='Focused logged Blast behaviour review')
parser.add_argument('--out',required=True,type=Path)
parser.add_argument('--games',type=int,default=24)
args=parser.parse_args()
if args.games < 1: parser.error('--games must be positive')
assert 'Dolmen Gate' in base and not set(('Pyroblast','Red Elemental Blast')) & set(base)
out=args.out;out.mkdir(parents=True,exist_ok=False)
with (out/'games.jsonl').open('w') as f:
 for bracket in ('B3','B4'):
  for card in ('Reference','Pyroblast','Red Elemental Blast'):
   deck=[card if x=='Dolmen Gate' and card!='Reference' else x for x in base]
   for i in range(args.games):
    seed=5610000000+i
    if bracket=='B3':
     cfg=b3.calibrated(); pod=b3.sample_profiles(seed,cfg)[1:];cls=T3
    else:
     cfg=b4.High.default_config();pod=[b4.plan(seed,j)['kind'] for j in range(3)];cls=T4
    cfg.limit=30
    t=cls(['pilot',*pod],seed,cfg,analysis_cards=[] if card=='Reference' else [card])
    if bracket=='B4':t.setup()
    t.prepare_sideboard(data,zones['Commander']+deck)
    r=run_table(t,bracket,i%4,30,fixture='blast-behaviour')
    log=t.analysis_log.export()
    f.write(json.dumps(dict(bracket=bracket,variant=card,seed=seed,outcome=r['outcome'],analysis=log),ensure_ascii=False)+'\n');f.flush()
print(out)
