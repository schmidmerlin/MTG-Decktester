"""Balanced one-for-one B4 screening, 300 valid paired games per incoming card."""
import argparse,csv,json,random
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .run_b4_individual_grid import play,sources,sha,write
ROOT=Path(__file__).resolve().parents[2]
POOL=ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json'

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('projects/zurgo/results/b4-36-screen-next'))
 p.add_argument('--workers',type=int,default=8);p.add_argument('--execute',action='store_true');a=p.parse_args()
 cfg=json.loads(POOL.read_text());deck=cfg['maindeck'];ins=cfg['testpool']
 outs=['Pitiless Plunderer','Mayhem Devil','Dolmen Gate','Belladonna Took','Windcrag Siege',
 'Firebender Ascension','Isshin, Two Heavens as One','Deflecting Swat','Untimely Malfunction',
 'Yawgmoth, Thran Physician','Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel']
 assert len(ins)==10 and len(set(outs))==11 and set(outs)<=set(deck) and not set(ins)&set(deck)
 if not a.execute:
  print(json.dumps(dict(mode='plan only',incoming=ins,outgoing=outs,n_per_incoming=300,bracket='B4'),indent=2));return
 from .sideboard_preflight import check_selected_pool
 pre=check_selected_pool()
 if not pre['ready']: raise RuntimeError('Pool preflight failed: '+str(pre))
 a.out.mkdir(parents=True,exist_ok=False)
 seed=5300000000
 write(a.out/'run.json',dict(bracket='B4',n_per_incoming=300,seed=seed,attempts_per_incoming=360,
   incoming=ins,outgoing=outs,deck=deck,deck_hash=sha(deck),sources=sources(),preflight=pre,
   design='One-for-one, balanced shuffled cuts per incoming, first 300 valid pairs; shared reference.'))
 seeds=[(seed+i,i%4) for i in range(360)]
 variants=[]
 for j,n in enumerate(ins):
  cuts=(outs*33)[:360];random.Random(seed+j).shuffle(cuts)
  for i,cut in enumerate(cuts):
   variants.append((j,i,cut,dict(maindeck=[n if x==cut else x for x in deck])))

 with ProcessPoolExecutor(max_workers=a.workers) as ex:
  ref=ex.submit(play,dict(maindeck=deck),seeds).result()
  batches=[variants[i:i+20] for i in range(0,len(variants),20)]
  results=list(ex.map(run_batch,[(b,seeds) for b in batches]))
 flat=[r for batch in results for r in batch]
 assert len(flat)==len(variants)
 valid={'win','loss','draw'}
 incoming=defaultdict(list);outgoing=defaultdict(list);pairs=defaultdict(list)
 raw=[]
 for (j,i,cut,v),r in zip(variants,flat):
  if r['outcome'] not in valid or ref[i]['outcome'] not in valid:continue
  if len(incoming[ins[j]])>=300:continue
  d=int(r['outcome']=='win')-int(ref[i]['outcome']=='win')
  item=(d,r,ref[i])
  incoming[ins[j]].append(item);outgoing[cut].append(item);pairs[ins[j],cut].append(item)
  raw.append(dict(incoming=ins[j],outgoing=cut,seed=seeds[i][0],outcome=r['outcome'],
      reference=ref[i]['outcome'],drawn=r['drawn'],played=r['played'],t4=r['t4']))
 assert all(len(incoming[n])==300 for n in ins), {n:len(v) for n,v in incoming.items()}
 def summary(name,items,label):
  n=len(items);delta=100*sum(x[0] for x in items)/n
  return {label:name,'n':n,'delta_pp':delta,
    'wr':100*sum(x[1]['outcome']=='win' for x in items)/n,
    'reference_wr':100*sum(x[2]['outcome']=='win' for x in items)/n}
 def csvwrite(path,rows):
  with path.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 insrows=[]
 for name,items in incoming.items():
  row=summary(name,items,'incoming')
  for k in ('drawn','played','t4'):
   sub=[x for x in items if name in x[1][k]]
   row[k+'_n']=len(sub)
   row[k+'_wr']=100*sum(x[1]['outcome']=='win' for x in sub)/len(sub) if sub else ''
  insrows.append(row)
 csvwrite(a.out/'incoming.csv',sorted(insrows,key=lambda x:-x['delta_pp']))
 csvwrite(a.out/'outgoing.csv',sorted([summary(n,v,'outgoing') for n,v in outgoing.items()],key=lambda x:-x['delta_pp']))
 csvwrite(a.out/'pairs.csv',[summary(n,v,'pair') for n,v in []]) if False else None
 csvwrite(a.out/'pairs.csv',[dict(incoming=n,outgoing=c,**{k:v for k,v in summary(n,v,'unused').items() if k!='unused'}) for (n,c),v in pairs.items()])
 with (a.out/'games.jsonl').open('w') as f:
  for r in raw:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 write(a.out/'summary.json',dict(valid_pairs=len(raw),incoming_counts={n:len(v) for n,v in incoming.items()},
   outgoing_counts={n:len(v) for n,v in outgoing.items()},
   note='Shared seeds and reference create dependence; pair cells are exploratory.'))
 print('Completed',len(raw),'valid pairs',flush=True)

def run_batch(args):
 batch,seeds=args
 return [play(v,[seeds[i]])[0] for j,i,cut,v in batch]

if __name__=='__main__':main()
