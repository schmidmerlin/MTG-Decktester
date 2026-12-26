from p0 import *
from evaluation import export,evaluate,win,ratio,weight
from compare import pair
from collections import defaultdict
def groups(stage):
 d=defaultdict(list)
 for l in gzip.open('../'+stage+'.jsonl.gz','rt'):
  r=json.loads(l);d[r[-1]].append(r)
 for k,a in d.items():assert len(set(r[0] for r in a))==len(a)
 return d
def ok(x):return x[1] not in ['open','draw']
def storm(x):return x[11].get('firstStorm',999)<=7
def cast(x):return x[4].get(cmd,999)<=4
def engine(x):return any(x[4].get(n,999)<=4 for n in (kat,I,EV))
tests=[cast,engine,storm,lambda x:storm(x) and win(x),lambda x:x[1]=='loss_combo',lambda x:x[11]['land4']<3,lambda x:win(x) and x[2]<=7,lambda x:x[8]>0]
labels=['Cmd T4','Manaengine T4','Storm T7','Storm T7 & Sieg','Comboverlust','<3 Länder T4','Sieg bis T7','Mulligan']
def summary(a):
 z=list(filter(ok,a));return [len(a),sum(map(win,z)),100*sum(map(win,z))/len(z),ratio(z)]+[ratio(z,f) for f in tests]
def show(k,r):print(k,*[round(v,2) if type(v)==float else v for v in r])
def analyse(stage):
 d=groups(stage);rs=[];cmp=[];base=d['V1']
 for k,a in d.items():
  if stage!='random':
   print(k,Counter(x[1] for x in a),'no cmd',sum(cmd not in x[4] for x in a),'opp',sum(cmd not in x[4] and x[11]['oppCmd']>0 for x in a),'katbuff',sum(x[11].get('katbuff',0) for x in a),Counter(x[11]['land4'] for x in a))
   show(k,summary(a));rs.append([k]+summary(a))
  if k=='V1':continue
  for tag,fn in [('Alle',lambda x:True)]+([('Typgleich',lambda x:landopt(x[11]['out'])==landopt(k))] if stage=='random' else []):
   pairs=[(x,y) for x,y in zip(base,a) if y[11]['out']!=k and fn(y) and ok(x) and ok(y)]
   x,y=zip(*pairs);v=pair(x,y)[0][1:];v+=[sum(win(t) and not win(s) for s,t in pairs),sum(win(s) and not win(t) for s,t in pairs)]+[ratio(y,f)-ratio(x,f) for f in tests]
   show(k+' '+tag,v);cmp.append([k,tag]+v)
 if rs:export('../'+stage+'.csv',['Liste','n','Siege','WR roh','WR gew.']+labels,rs)
 export('../'+stage+'_delta.csv',['Liste','Slots','Paare','offen nach Filter','Basis','Variante','Δ WR','95% unten','95% oben','Neu gewonnen','Neu verloren']+['Δ '+s for s in labels],cmp)
if __name__=='__main__':analyse(sys.argv[1])
