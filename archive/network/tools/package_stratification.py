"""Post-hoc overlap-weighted cast comparisons in creature/turn bands."""
import sys,json,gzip,math,collections
from pathlib import Path
sys.path.insert(0,str(Path('baseline_v06/engine').resolve()))
from package_events import cast_contexts
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('run',type=Path)
p=parser.parse_args().run
pairs=[('Jetmir, Nexus of Revels','Aragorn, the Uniter'),('Overwhelming Stampede','Fyndhorn Elves'),('Intruder Alarm','Selvala, Heart of the Wilds'),('Archivist of Oghma','Kinnan, Bonder Prodigy'),('Aragorn, the Uniter','Jetmir, Nexus of Revels'),('Beast Whisperer','Chulane, Teller of Tales'),('Bloom Tender','Intruder Alarm')]
d=collections.Counter()
for part,shard in enumerate(json.load(open(p/'run.json'))['shards']):
 for line in gzip.open(p/shard,'rt'):
  r=json.loads(line)
  if r['outcome'] not in ('win','loss','draw'):continue
  win=r['outcome']=='win';first={}
  for e,b in cast_contexts(r['events']):first.setdefault(e['card'],(e,b))
  for a,b in pairs:
   if a not in first:continue
   e,board=first[a];present=b in board
   band=(0 if e['creatures']<=2 else 1 if e['creatures']<=5 else 2,0 if e['turn']<=4 else 1 if e['turn']<=7 else 2)
   d[a,b,band,present,'n']+=1;d[a,b,band,present,'w']+=win
out=[]
for a,b in pairs:
 for part in [0]: # combined
  bands={k[2] for k in d if k[0]==a and k[1]==b}
  z=[]
  for band in bands:
   n0=d[a,b,band,False,'n'];n1=d[a,b,band,True,'n']
   if min(n0,n1)<5:continue
   w0=d[a,b,band,False,'w'];w1=d[a,b,band,True,'w']
   z.append((n0*n1/(n0+n1), w1/n1-w0/n0,n0,n1))
  weight=sum(x[0] for x in z)
  out.append(dict(card=a,permanent=b,overlap_weighted_difference=sum(x[0]*x[1] for x in z)/weight if weight else None,
                  included_absent=sum(x[2] for x in z),included_present=sum(x[3] for x in z),strata=len(z)))
(p/'analysis'/'stratified.json').write_text(json.dumps(out,indent=2)+'\n')
for x in out:print(x['card'],'/',x['permanent'],round(100*x['overlap_weighted_difference'],1),x['included_present'],x['included_absent'])
