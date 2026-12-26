from dual import *
import pod as source
from b4 import plan
from all_ramp import FullRamp
class Reference(FullRamp):
 keep_score=Hero.keep_score
 scenario_deck=MAIN_DECK
 def note(g,event,**kw):
  g.ev.append(dict(event=event,round=getattr(g,'round',0),**kw))
 def draw(g,k=1,source=None):
  for n in g.lib[-k:] if k>0 else []:g.note('drawcard',card=n,source=source)
  return super().draw(k,source)
 def cast_triggers(g,n):
  g.note('castcard',card=n)
  super().cast_triggers(n)
 def playland(g,n):
  if not getattr(g,'fetching',False):g.note('drop',card=n)
  super().playland(n)
 def access(g,n,kind='other'):
  if kind in ('return','tutor'):g.note('accesscard',card=n,source=kind)
  return super().access(n,kind)
def ref(k,j,base):
 pod=list(itertools.permutations(B4[k]))[(j//4)%6]
 seed=base+k*1600+8*(j//4)+j%4
 g=Reference(seed,'B4',custom=list(MAIN_DECK));g.ev=[]
 g.note('keep',cards=g.initial[:],seat=g.seat)
 keys=dict(zip(PLANS,source.plans))
 for i,name in enumerate(pod):
  kind=keys[name];r=random.Random(710000000+4*seed+i)
  r.choices(list(source.plans),[x[0] for x in source.plans.values()])
  _,delta,qty,prof,lines,_=source.plans[kind]
  intent=r.randrange(100)<75+delta;enabled=r.random()<.5 and intent
  line=r.choice(lines);start=r.choice([6,6,7,8]);slots=r.sample(range(1,100),qty)
  q=plan(seed,i,name)
  assert (q['start'],q['slots'],q['enabled'])==(start,slots,enabled)
  assert dict(zip('Tapper Commander Faehigkeit Zauber Artefakt Gratis Reanimation Friedhof'.split(),'tap commander ability spell artifact free reanimate grave'.split()))[line]==q['line']
  g.rivals[i]=source.Rival(kind,intent,enabled,line,start,slots)
 a=g.play()
 assert a[4]==g.end and g.seat==seed%4 and len(g.initial)==7-max(0,g.mulls-1)
 if g.end=='win':assert not g.live()
 assert Counter(e['card'] for e in g.ev if e['event']=='castcard')==Counter(n for _,n in g.cast_log)
 return dict(seed=seed,pod=pod,seat=g.seat,table=k,br='ref',round=a[5],outcome='loss' if g.end.startswith('loss') else 'limit' if g.end=='open' else g.end,route=g.end,events=g.ev,mulls=g.mulls,protection=g.windows,mana=g.diag.get('manaUsed',{}),effects=g.logx)
if __name__=='__main__':
 n,base=map(int,sys.argv[1:])
 for k in range(4):
  for j in range(n):
   try:r=ref(k,j,base)
   except Exception:
    traceback.print_exc();r=dict(table=k,j=j,outcome='error')
   print(json.dumps(r))
