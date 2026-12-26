from next import *
from pathlib import Path
import gzip,sys,time
V=[x[2:] for x in Path('../Aragorn_V1_100.txt').read_text().splitlines() if x]
assert V.pop()==cmd and len(set(V))==len(V)==99
cuts=list((Counter(deck)-Counter(V)).elements())
assert len(cuts)==9 and mv(PD)==3
class Base(Next):
 def playland(g,n):
  if n in FETCH:g.diag['fetch '+n]+=1
  if n in SHOCK:
   g.diag['shock '+n]+=1
   # No need for an untapped source if even the total nominal mana is short for any play.
   capacity=1+sum(max(map(len,opts)) for p,opts,r in g.sources(cmd) if opts)
   rest=[x for x in g.hand if not land(x) and x!=n]
   tapped=g.life<=2 or (capacity<4 and not any(mv(x)<=capacity or x in [FL,fg] for x in rest) and not g.has('Skullclamp') and not g.has(SI))
  super().playland(n)
  if n in SHOCK and tapped and g.lastSpell!='Farseek':
   g.board[-1]['tap']=True;g.life+=2;g.diag['tappedShock']+=1
 def katbuff(g):
  ok=super().katbuff()
  if ok:g.diag['katbuff']+=1
  return ok
 def results(g):
  r=super().results()
  r[11].update(oppCmd=g.commander_opportunity or 0,land4=g.t4,targets=sorted(g.tutored),peak=max(g.tr.creatures.values(),default=0),minlib=g.minlib)
  return r
def trial(job):
 j,s,k,d,out=job
 try:
  g=Base(s,k,custom=d[:]);row=g.results()
  row[11]['out']=out
  return json.dumps(row,ensure_ascii=False)
 except Exception:
  print('ERROR',j,s,k,out,flush=True);raise
def batch(name,jobs):
 start=time.time()
 with multiprocessing.Pool(8) as mp,gzip.open('../'+name+'.jsonl.gz','xt') as f:
  for i,line in enumerate(mp.imap(trial,jobs,chunksize=6),1):
   f.write(line+'\n')
   if i%1000==0:print(i,round(time.time()-start,2),flush=True)
 print(name,i,round(time.time()-start,2))
def jobs(stage,n,base):
 for j in range(n):
  s=seed_for(j,base)
  if stage=='baseline':
   yield j,s,'B4',deck,''
   yield j,s,'V1',V,''
  elif stage=='random':
   yield j,s,'V1',V,''
   ix=random.Random(4102+j//99).sample(range(99),99)[j%99]
   for c in cuts:
    d=V.copy();d[ix]=c
    yield j,s,c,d,V[ix]
  else:
   for k,repl in json.load(open('../Versionen.json')).items():
    d=[repl.get(x,x) for x in V]
    assert len(set(d))==99 and sum(map(landopt,d))==38 and set(repl)<=set(V)
    yield j,s,k,d,''
if __name__=='__main__':
 stage,n,base=sys.argv[1:]
 batch(stage,jobs(stage,int(n),int(base)))
