from portable_updates import PortableUpdates
from profile_answers import HighAnswers
"""Aragorn pod plans ported to the shared permanent and combat model."""
import random
from planned import Planned
from combat_blueprint import CombatBlueprint
# weight, intent, answers, line options, body distribution and attack rate
PLANS={
 'board':(30,60,4,'tap commander tap ability',(40,15,10,70)),
 'ramp':(20,70,4,'commander tap spell commander',(25,10,25,45)),
 'artifacts':(15,85,5,'artifact artifact free ability',(25,10,25,45)),
 'graveyard':(15,85,5,'reanimate reanimate grave commander',(10,8,2,10)),
 'spells':(10,90,6,'grave free spell spell',(10,8,2,10)),
 'control':(10,85,8,'spell artifact commander free',(15,8,2,15))}
PRESSURE={'board':(25,5,5),'control':(25,15,30),'build':(15,25,10),'chain':(15,5,25)}

def plan(seed,index,forced=None):
 r=random.Random(710000000+4*seed+index)
 kind=r.choices(list(PLANS),[p[0] for p in PLANS.values()])[0]
 kind=forced or kind
 _,intent,n,lines,_=PLANS[kind]
 wants=r.randrange(100)<intent
 assembled=r.random()<.5
 return dict(kind=kind,intent=wants,enabled=wants and assembled,line=r.choice(lines.split()),
             start=r.choice([6,6,7,8]),slots=r.sample(range(1,100),n),done=False)


class High(HighAnswers,PortableUpdates,CombatBlueprint,Planned):
 allowed=tuple(PLANS)
 profiles=PLANS
 pressure_rates=PRESSURE
 make_plan=staticmethod(plan)
 control_profiles=('control','spells')
 stack_rates=dict(board=0,ramp=10,graveyard=10,artifacts=25,spells=40,control=60)
 ramp_rates={k:{'artifacts':.60,'ramp':.38}.get(k,.24) for k in PLANS}
 rock_caps={k:{'artifacts':3,'ramp':2}.get(k,1) for k in PLANS}
 grave_rates={k:.55 if k=='graveyard' else .05 for k in PLANS}
 spell_rates={k:.75 if k in ('spells','control') else .40 for k in PLANS}
 engine_rates={k:.35 if k in ('artifacts','spells','control') else .12 for k in PLANS}
 finishers={'board':(.08,'wide'),'ramp':(.16,'power')}
 inclusion=(1020/3480,795/3480,541/3480,506/3480,309/3480,235/3480,.10,646/3480,407/3480,.135)

 # Probability of assembly after a failed eligible turn or disruption.
 combo_base=.10
 combo_growth=.10
 combo_cap=.80
