from dual import *
from all_ramp import FullRamp
import statistics as st
class Legacy(FullRamp):
 keep_score=Hero.keep_score
 scenario_deck=MAIN_DECK
def fixture(line):
 t=Four(112000,B4[0]);g=t.g;g.hand=[];g.board.clear();g.opp=0;t.active=1;t.round=6
 for q in t.plans.values():q['slots']=[]
 t.plans[1].update(enabled=True,start=6,line=line)
 p=t.players[1];p.turns=6;p.mana=6
 return t
for line,name in [('grave','Drannith Magistrate'),('reanimate','Containment Priest'),('free','Lavinia, Azorius Renegade')]:
 t=fixture(line);t.g.addperm(name);t.mirror();t.attempt(1);assert t.winner is None and not t.plans[1]['done']
 t.g.board.clear();t.mirror();t.attempt(1);assert t.winner==1
t=fixture('commander');t.g.hand=['Fierce Guardianship'];t.g.addperm(cmd);t.attempt(1);assert t.winner==1
t=fixture('spell');t.g.hand=['Fierce Guardianship'];t.g.addperm(cmd);t.attempt(1);assert t.winner is None and not t.plans[1]['enabled'] and not t.g.hand
t=fixture('artifact');t.attempt(1);assert t.winner is None
t.remove(t.pieces(1,'part')[0],'exile','test',0);t.attempt(1);assert t.winner is None and not t.plans[1]['enabled']
print('6 B4 interface checks passed')
if __name__=='__main__':
 rows=[]
 for k in range(4):
  for j in range(12):
   r=one(4,k,j,887200);g=Legacy(r['seed'],'B4',custom=list(MAIN_DECK))
   assert g.initial==r['events'][0]['cards']
   a=g.play();rows.append((r['seed'],r['outcome'],r['round'],a[4],a[5],r['route']))
 print(Counter(x[1] for x in rows),Counter(x[3] for x in rows))
 print('median end',st.median(x[2] for x in rows),st.median(x[4] for x in rows))
 print('median win',st.median(x[2] for x in rows if x[1]=='win'),st.median(x[4] for x in rows if x[3]=='win'))
 json.dump(rows,open('validation.json','w'))
