"""Sequential selected swaps, then independent Mayhem Devil alternatives."""
import argparse,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .run_b4_individual_grid import play,sha,sources
def replace(deck,cut,inc):
 assert deck.count(cut)==1 and inc not in deck
 return [inc if n==cut else n for n in deck]
ROOT=Path(__file__).resolve().parents[2]
POOL=ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json'
FIRST=[('Blade Historian','Pitiless Plunderer'),('Arcane Signet','Dolmen Gate'),
       ('Ophiomancer','Yawgmoth, Thran Physician')]
def evaluate(ex,deck,inc,cut,seed):
 new=replace(deck,cut,inc);pairs=[]
 for start in range(0,700,50):
  seeds=[(seed+i,i%4) for i in range(start,start+50)]
  a,b=ex.map(play,[dict(maindeck=deck),dict(maindeck=new)],[seeds,seeds])
  pairs.extend((x,y) for x,y in zip(a,b) if x['outcome'] in ('win','loss','draw') and y['outcome'] in ('win','loss','draw'))
  if len(pairs)>=500:break
 if len(pairs)<500:raise RuntimeError('Insufficient valid pairs')
 pairs=pairs[:500]
 wa=sum(a['outcome']=='win' for a,b in pairs);wb=sum(b['outcome']=='win' for a,b in pairs)
 ds=[int(b['outcome']=='win')-int(a['outcome']=='win') for a,b in pairs]
 d=sum(ds)/500;se=(sum((v-d)**2 for v in ds)/499/500)**.5
 return dict(incoming=inc,outgoing=cut,n=500,ref_wins=wa,swap_wins=wb,delta_pp=100*d,
             lo_pp=100*(d-1.96*se),hi_pp=100*(d+1.96*se),accepted=wb>wa,
             ref_hash=sha(deck),swap_hash=sha(new))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=8);a=p.parse_args()
 cfg=json.loads(POOL.read_text());deck=cfg['maindeck'];remaining=[n for n in cfg['testpool'] if n not in {x for x,y in FIRST}]
 assert all(x in cfg['testpool'] and y in deck for x,y in FIRST)
 assert 'Mayhem Devil' in deck
 a.out.mkdir(parents=True,exist_ok=False)
 (a.out/'run.json').write_text(json.dumps(dict(bracket='B4',n=500,seed=5400000000,
    first=FIRST,remaining=remaining,alternative_cut='Mayhem Devil',sources=sources(),
    deck=deck,method='Sequential first three; remaining alternatives compared independently against final accepted reference.'),indent=2))
 results=[]
 with ProcessPoolExecutor(max_workers=a.workers) as ex:
  for i,(inc,cut) in enumerate(FIRST):
   r=evaluate(ex,deck,inc,cut,5400000000+i*10000);results.append(r)
   if r['accepted']:deck=replace(deck,cut,inc)
   (a.out/'results.json').write_text(json.dumps(results,indent=2))
   print(inc,cut,r['delta_pp'],flush=True)
  ref=deck
  for inc in remaining:
   if inc in ref:continue
   r=evaluate(ex,ref,inc,'Mayhem Devil',5400100000);r['accepted']=False
   results.append(r);(a.out/'results.json').write_text(json.dumps(results,indent=2))
   print(inc,'Mayhem Devil',r['delta_pp'],flush=True)
 (a.out/'reference.json').write_text(json.dumps(ref,indent=2))
if __name__=='__main__':main()
