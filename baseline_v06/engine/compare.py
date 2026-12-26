"""Explicit future comparison for one arm at a time. Not used by the pilot."""
from evaluation import *
from next import Next,seed_for
def pair(a,b):
 assert [x[0] for x in a]==[x[0] for x in b]
 pairs=[(x,y) for x,y in zip(a,b) if x[1] not in ('draw','open') and y[1] not in ('draw','open')]
 if len(pairs)<2:raise ValueError('Too few pairs')
 x,y=zip(*pairs)
 def est(z,fn):return sum(weight(r)*fn(r) for r in z)/sum(map(weight,z))
 def row(label,fn):
  u,v=est(x,fn),est(y,fn);n=len(x)
  s,t=sum(map(weight,x))/n,sum(map(weight,y))/n
  se=sqrt(sum((weight(j)*(fn(j)-v)/t-weight(i)*(fn(i)-u)/s)**2 for i,j in pairs)/(n*(n-1)))
  return [label,n,len(a)-n,100*u,100*v,100*(v-u),100*(v-u-1.96*se),100*(v-u+1.96*se)]
 return [row('WR',win),row('Sieg bis T7',lambda r:win(r) and r[2]<=7),row('Sieg und Storm bis T7',lambda r:win(r) and r[11].get('firstStorm',999)<=7),row('Sieg und T1 Dork',lambda r:win(r) and any(r[11].get('T1 '+n) for n in [EL,EM,'Delighted Halfling','Birds of Paradise','Noble Hierarch',"Avacyn's Pilgrim"]))]
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('arm',choices=list(variants)[1:]);p.add_argument('--n',required=True,type=int);p.add_argument('--start',required=True,type=int);p.add_argument('--freigegeben',required=True,action='store_true')
 args=p.parse_args();assert args.n>=2 and args.start%8==0
 dest=Path('../Vergleich')/str(args.start)/args.arm;dest.mkdir(parents=True,exist_ok=False)
 def batch(k):
  z=[Next(seed_for(j,args.start),k).results() for j in range(args.n)]
  evaluate(z,dest/k)
  (dest/(k+'.jsonl')).write_text(''.join(json.dumps(v,ensure_ascii=False)+'\n' for v in z))
  return z
 export(dest/'Paare.csv',['Wert','Paare','Ausgeschlossen','Basis %','Variante %','Δ PP','Untergrenze','Obergrenze'],pair(batch('B4'),batch(args.arm)))
