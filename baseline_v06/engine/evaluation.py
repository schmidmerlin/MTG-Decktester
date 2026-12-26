from config import *
from math import sqrt
from collections import defaultdict
from pathlib import Path
import csv,json
def ess(w):return sum(w)**2/sum(i*i for i in w) if w else 0
def win(x):return x[1]=='win'
def weight(x):return wt(x[2])
def ratio(z,fn=win):
 return 100*sum(weight(x)*fn(x) for x in z)/sum(map(weight,z)) if z else None
def export(path,head,data):
 with open(path,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(head)
  for row in data:w.writerow(['' if x is None else ('%.3f'%x).replace('.',',') if isinstance(x,float) else x for x in row])
def evaluate(a,root):
 root=Path(root);root.mkdir(exist_ok=True,parents=True)
 assert len(set(r[0] for r in a))==len(a) and len(set(r[13] for r in a))==1
 allgames=a;a=[x for x in a if x[1] not in ('draw','open')]
 c=Counter(x[1] for x in allgames)
 def storm(x):return x[11].get('firstStorm',999)<=7
 def dork(x):return any(x[11].get('T1 '+n) for n in [EL,EM,'Gilded Goose','Fyndhorn Elves','Delighted Halfling','Birds of Paradise','Noble Hierarch',"Avacyn's Pilgrim"])
 tests=[('Alle',lambda x:True),('T1 Dork',dork),('T1 Value',lambda x:any(x[11].get('T1 '+n) for n in [INS,ch,S,Q,M])),('Commander bis T3',lambda x:x[4].get(cmd,999)<=3),('Manaengine bis T4',lambda x:any(x[4].get(n,999)<=4 for n in (kat,EV,I))),('Storm bis T7',storm),('Mind. 4 Angreifer verfügbar',lambda x:x[11].get('wide',0)>0)]
 out=[]
 for label,cond in tests:
  z=[x for x in a if cond(x)]
  out.append([label,len(z),sum(map(win,z)),sum(map(weight,z)),ratio(z),ratio(a,lambda x:cond(x) and win(x)),ratio(z,lambda x:win(x) and x[2]<=7)])
 export(root/'Muster.csv',['Muster','n','Siege','Gewicht','WR gew. %','Gemeinsame Siege je 100 Partien gew.','WR bis T7 gew. %'],out)
 export(root/'Ausgang.csv',['Ausgang','n','Gewicht'],[[k,c[k],sum(weight(x) for x in allgames if x[1]==k)] for k in ('win','loss_combo','loss_life','loss_draw','draw','open')])
 from extra import extra
 extra(a,root,library(a[0][13]),export,weight)
 w=[(x,y) for x in a for y in x[12]]
 out=[]
 for st,cond in [('Alle',lambda t:True),('T8+',lambda t:t>=8),('T13–15',lambda t:13<=t<=15),('T16+',lambda t:t>=16)]:
  for label,ok,col in [('Einzelziel',lambda y:y[1]=='spot',4),('Einzelziel Key',lambda y:y[1]=='spot' and y[3],5),('Wipe teilweise',lambda y:y[1]!='spot',4),('Wipe komplett',lambda y:y[1]!='spot',6),('Wipe alle Keys',lambda y:y[1]!='spot' and y[3],7)]:
   z=[(x,y) for x,y in w if cond(y[0]) and ok(y)]
   vals=[sum(y[col]>=i for x,y in z) for i in (1,2)]
   frac=[100*sum(weight(x) for x,y in z if y[col]>=i)/sum(weight(x) for x,y in z) if z else None for i in (1,2)]
   out.append([st,label,len(z),*vals,*frac])
 export(root/'Protection.csv',['Runden','Gruppe','Fenster','>=1 n','>=2 n','>=1 % gew.','>=2 % gew.'],out)
 out=[]
 acc=defaultdict(Counter);st=Counter();op=defaultdict(list)
 for x,y in w:
  for n in y[8]:op[n].append((x,y))
 for x in a:
  for label,values in x[7].items():
   for n,v in values.items():acc[label][n]+=weight(x)*v
  for t,v in x[9]['manaByCasts'].items():
   if t!='opponent' and int(t)>=4:
    for n,b in v.items():st[n]+=weight(x)*b
 for n in sorted(set(library(a[0][13]))|{cmd}):
  reasons=[];v=[]
  for t,limit,minn in [(4,18,150),(999,38,300)]:
   z=[x for x in a if n in x[3] and x[3][n]<=t and n!=cmd]
   eff=ess([weight(x) for x in z]);p=ratio(z);v.extend([len(z),eff,p])
   if eff>=minn and p<limit:reasons.append('T4' if t==4 else 'Gesamt')
  counts=[acc[s][n] for s in ('mana','manaFull','hasteShare','needed','stop','delay','absorbed','key')]
  sm=st[n]
  opp=op[n]
  out.append([n,*v,'+'.join(reasons),*counts,sm,sum(weight(x) for x,y in opp),sum(weight(x) for x,y in opp if y[4]==1)])
 export(root/'Karten.csv',['Karte','n T4','eff T4','WR T4 %','n D','eff D','WR D %','WR Prüfgrund','Mana T7','Mana gesamt','Haste-Schaden','Entscheidend','Stopps','Delay','Removal gebunden','Keys gerettet','Mana Storm','Optionen','Einzige Option'],out)
 export(root/'Removal.csv',['Spell','B4 Anteil %','in 3 Gegnerlisten je Spiel total n','Einsätze n','Einsätze gew.'],[[n,100*v if v else None,sum(x[11].get('included '+n,0) for x in a),sum(x[11].get('cast '+n,0) for x in a),sum(weight(x)*x[11].get('cast '+n,0) for x in a)] for n,v in list(rates.items())+[(n,0) for n in ['OtherExile','OtherDestroy','OtherBounce']]])
 export(root/'KeyPieces.csv',['Karte','Spot Ziele gew.','Ohne Antwort gew.','>=2 Antworten gew.'],[[n,*[sum(weight(x) for x,y in w if y[1]=='spot' and n in y[9] and f(y[4])) for f in [lambda v:True,lambda v:v==0,lambda v:v>=2]]] for n in sorted({n for x,y in w if y[1]=='spot' for n in y[9]})])
if __name__=='__main__':evaluate([json.loads(l) for l in open('../Pilot.jsonl')],'../Pilot')
