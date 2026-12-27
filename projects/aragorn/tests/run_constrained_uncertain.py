"""Constrained B4 swaps for the reviewed Uncertain pool."""
import argparse,json,random,statistics,subprocess,sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_accepted_exploratory as r

ROOT=Path(__file__).resolve().parents[3]

def pick(pool,need,k,rng):
    preferred=[n for n in pool if n in need]
    result=rng.sample(preferred,min(k,len(preferred)))
    return result+rng.sample([n for n in pool if n not in result],k-len(result))

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=8)
 p.add_argument('--max-games',type=int,default=20000);p.add_argument('--seed',type=int,default=20270101)
 a=p.parse_args()
 if not 1<=a.workers<=32 or a.max_games<1:p.error('invalid limits')
 if not r.validate()['ready']:p.error('pool validation failed')
 review=json.loads((ROOT/'projects/aragorn/results/2026-12-27-b4-uncertain-review/decisions.json').read_text())
 outs=[x['card'] for x in review if x['action']=='Test out']
 ins=[x['card'] for x in review if x['origin']=='Testboard']
 main=list(r.base.engine.original_main);land=r.base.is_land
 assert set(outs)<=set(main) and set(ins)<=set(r.names) and len(outs)>=4
 a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
 rng=random.Random(a.seed);obs={n:Counter() for n in ins};removed={n:Counter() for n in outs}
 variants=[];blocks=[];outcomes=Counter();total=0
 cfg=dict(status='running',bracket='B4',swaps=4,mean_drawn_per_block=2,workers=a.workers,
   batch=4,block_cap=300,max_games=a.max_games,selection_seed=a.seed,game_seed_start=600000,
   in_pool=ins,out_pool=outs,review='2026-12-27-b4-uncertain-review',
   in_targets=dict(drawn=100,t4=40,blocks=20),out_targets=dict(absent_games=100,blocks=20),
   land_count=sum(map(land,main)),gc_limits=False,
   selection='Uniform within undercovered groups, random fillers; exact land count')
 def needs_in():return {n for n,c in obs.items() if c['drawn']<100 or c['t4']<40 or c['blocks']<20}
 def needs_out():return {n for n,c in removed.items() if c['games']<100 or c['blocks']<20}
 def select():
  ni,no=needs_in(),needs_out()
  il=[n for n in ins if land(n)];ol=[n for n in outs if land(n)]
  # While any land needs coverage, pair one land with one land.
  q=int(bool((set(il)&ni or set(ol)&no) and il and ol))
  ai=pick(il,ni,q,rng)+pick([n for n in ins if not land(n)],ni,4-q,rng)
  ao=pick(ol,no,q,rng)+pick([n for n in outs if not land(n)],no,4-q,rng)
  assert len(ai)==len(ao)==4 and sum(map(land,ai))==sum(map(land,ao))
  return dict(id=len(variants),added=ai,removed=ao,
   deck_sha256=r.base.digest(sorted((set(main)-set(ao))|set(ai))))
 r.base.write_json(a.out/'run.json',cfg)
 with (a.out/'games.jsonl').open('x',encoding='utf8') as f,Pool(a.workers) as pool:
  while (needs_in() or needs_out()) and total<a.max_games:
   v=select();variants.append(v);draws=0;bg=0;valid=0
   while draws<8 and bg<300 and total<a.max_games:
    size=min(4,300-bg,a.max_games-total)
    jobs=[('B4',v,600000+total+j) for j in range(size)]
    for g in pool.imap(r.base.engine.task,jobs,chunksize=1):
     total+=1;bg+=1;outcomes[g['outcome']]+=1
     f.write(json.dumps(g,ensure_ascii=False,separators=(',',':'))+'\n')
     if g['outcome'] not in ('win','loss','draw'):continue
     valid+=1
     for n in v['added']:
      acc=g['access'].get(n)
      if acc and acc['origin'] in ('opening','normal','extra'):
       draws+=1;obs[n]['drawn']+=1
       if acc['turn']<=4:obs[n]['t4']+=1
     for n in v['removed']:removed[n]['games']+=1
    if outcomes['error']:break
   if valid:
    for n in v['added']:obs[n]['blocks']+=1
    for n in v['removed']:removed[n]['blocks']+=1
   blocks.append(dict(id=v['id'],games=bg,valid=valid,mean_drawn=draws/4,cap_hit=bg==300 and draws<8))
   if len(blocks)%100==0:print('blocks',len(blocks),'games',total,'in left',len(needs_in()),'out left',len(needs_out()),flush=True)
   if outcomes['error']:break
 cfg.update(status='finished' if not needs_in() and not needs_out() and not outcomes['error'] else 'incomplete',
  games_completed=total,outcomes=dict(outcomes),blocks=len(blocks),in_counts=obs,out_counts=removed,
  remaining_in=sorted(needs_in()),remaining_out=sorted(needs_out()))
 for name,data in [('run.json',cfg),('selection.json',variants),('blocks.json',blocks)]:r.base.write_json(a.out/name,data)
 print({k:cfg[k] for k in ('status','games_completed','outcomes','blocks','remaining_in','remaining_out')},flush=True)
 if cfg['status']!='finished':raise SystemExit('Incomplete; coverage recorded')
 subprocess.run([sys.executable,str(Path(__file__).with_name('report_randomswap.py')),str(a.out),str(a.out/'report'),
   '--pool',str(ROOT/'projects/aragorn/accepted_exploratory_pool.json')],check=True,cwd=ROOT)

if __name__=='__main__':main()
