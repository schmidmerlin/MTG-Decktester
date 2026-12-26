from study import *
import json
class Monitor(Game107):
 def __init__(g,s,d):
  g.logx=defaultdict(Counter);g.gr=Counter();g.fx=Counter();g.be=Counter();g.charm=False;g.hits=[];g.casting=False
  super().__init__(s,d)
 def hero(g,t,e):
  g.gr.clear();g.fx.clear();g.be.clear();g.charm=False
  super().hero(t,e)
 def cast_triggers(g,n):
  g.casting=True
  super().cast_triggers(n)
  g.casting=False
 def token(g,kind='human'):
  p=super().token(kind)
  p['owner']=('Torens, Fist of the Angels' if kind=='twotone' else 'Forth Eorlingas!' if kind=='knight' else cmd if g.casting else Q)
  return p
 def damage(g,d,commander=False):
  was=g.live();super().damage(d,commander)
  if was and not g.live():g.logx['burn'][cmd]=1;g.logx['needed'][cmd]=1
 def recordhit(g,i,p,d):
  n=p.get('owner',p['n']);a=Counter({n:d})
  pt=g.effective_power(p);double=int(bool(p.get('double')));scale=1+double
  def mod(x,b):
   if b>0:a[x]=max(a[x],min(d,b*scale))
  if p['human']:
   if g.has(grem) and len(g.humans())>=4:mod(grem,2)
   if p['n']!=ky:mod(ky,sum(t['counters'] for t in g.permanents(ky)))
   if p['n']!=cop and g.has(cop):mod(cop,1)
  mod(ber,g.be[p['id']]);mod(cmd,g.gr[p['id']]);mod('Finale of Devastation',g.fx[p['id']])
  if g.charm and p['n']==cmd and double and g.jet()<3:a[BC]=min(d,pt)
  if g.jet():
   a[jet]=max(a[jet],min(d,g.jet()*scale+(pt-g.jet() if g.jet()==3 and not (g.charm and p['n']==cmd) else 0)))
  if p['turn']==g.turn and p['token']!='knight':
   opts=[x for x in [CR,'Temur Ascendancy',"Samut, Hazoret's Champion"] if g.has(x)]
   if p['id']==g.greaves_id:opts+=['Lightning Greaves']
   if p['id'] in g.fx:opts+=['Finale of Devastation']
   if len(opts)==1:a[opts[0]]=d
  g.attribute(p,d,a);g.hits.append((i,p['n']==cmd,a))
 def combat(g):
  g.hits=[];g.realhp=g.combat_hp();super().combat()
  if g.live() or not g.hits:return
  for i in range(3):
   lost=Counter();clost=Counter()
   for j,c,a in g.hits:
    if j==i:
     lost.update(a)
     if c:clost.update(a)
   for n,v in lost.items():
    g.logx['swing'][n]=1
    if g.realhp[i]+v>0 and (g.infect or g.cd[i]-clost[n]<21):g.logx['needed'][n]=1
 def wait(g,i,why):
  n=E if why=='Ranger vor Cast' else why
  if n in g.testdeck:g.logx['delay'][n]+=1
  super().wait(i,why)
 def finish(g,i,why):
  n=P if why=='Priest im Flash' else why
  if n in g.testdeck:g.logx['stop'][n]+=1
  super().finish(i,why)
 def check(g,i,e):
  before=g.stats['lavinia'];super().check(i,e)
  if e==1 and g.stats['lavinia']>before and g.creatures():g.logx['taxwipe'][V]+=1
 def stop(g,i):
  a=super().stop(i)
  if a and g.opp>=0 and g.creatures():
   n=g.cast_log[-1][1];g.logx['counterwipe'][n]+=1;g.logx['saved'][n]+=len(g.creatures())
  return a
 def wipe(g,destroy):
  orig={p['id']:p['n'] for p in g.creatures()};idx=len(g.cast_log);bor=g.stats['boromir']
  super().wipe(destroy)
  survivors={p['id'] for p in g.creatures()+g.phased}
  num=len(set(orig)&survivors)
  if num:
   if bor<g.stats['boromir']:n=B
   elif len(g.cast_log)>idx:n=g.cast_log[-1][1]
   else:n=PD
   g.logx['shield'][n]+=1;g.logx['saved'][n]+=num
  if EV in orig.values() and not g.permanents(EV)==[] and not g.permanents(EV)[0]['cre']:g.logx['return'][EV]+=1
