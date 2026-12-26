from suite import *
from collections import defaultdict,Counter
MA='Mass Appeal'
POLICIES=('bisher','ohneLaender','halb','beides')
DEFAULT='beides'
def weight(card,mode=DEFAULT):
 if land(card):return 0 if mode in ('ohneLaender','beides') else 1
 return .5 if mode in ('halb','beides') and mv(card)<=1 else 1
def score(hand,spell,mode=DEFAULT):
 return sum(weight(c,mode) for c in hand if c!=spell)
class Weighted(Game2):
 def __init__(self,s,f,p,mode=DEFAULT):
  super().__init__(s,f,p);self.mode=mode;self.equal=set(POLICIES);self.decisions=[]
 def skip(self,n,plan,x):
  if n not in (MA,KD):return False
  values={mode:score(self.hand,n,mode) for mode in POLICIES}
  hold=values[self.mode]>2
  self.equal={mode for mode in self.equal if (values[mode]>2)==hold}
  self.decisions.append((self.turn,n,hold))
  return hold
def run(r):
 key=[r['seed'],r['field'],r['profile']]
 if not {MA,KD}.intersection(r['cast'].split('|')):return key+[r['result']]*4+['']*4+[0]*4
 outcomes={};casts={};changes={}
 for mode in POLICIES:
  if mode in outcomes:continue
  g=Weighted(int(r['seed']),int(r['field']=='3.5'),['Aggro','Control','Board','Combo'].index(r['profile']),mode)
  g.play();assert mode in g.equal
  for v in g.equal:
   outcomes[v]=g.end;casts[v]='|'.join(str(t)+('M' if n==MA else 'K') for t,n in g.cast_log if n in (MA,KD))
   changes[v]=int('bisher' not in g.equal)
 return key+[d[k] for d in (outcomes,casts,changes) for k in POLICIES]
if __name__=='__main__':
 rows=list(csv.DictReader(open('Referenz.csv')))
 assert len(rows)==24576
 with multiprocessing.Pool(8) as pool,open('Partien.csv','w') as out:
  w=csv.writer(out);w.writerow(['seed','field','profile']+[a+b for a in ('','cast_','changed_') for b in POLICIES])
  for row in pool.imap(run,rows,chunksize=16):w.writerow(row)
