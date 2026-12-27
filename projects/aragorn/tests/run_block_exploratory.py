"""Full-pool exploratory blocks with a mean natural-draw stopping threshold."""
import argparse,json,random,statistics,subprocess,sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import run_accepted_exploratory as r

def swap_count(size):
    if size<1:return 0
    if size<=5:return max(1,size//2)
    if size<=15:return 3
    if size<=30:return 5
    if size<=50:return 6
    if size<=75:return 8
    return 10

def select(main,side,k,needs,rng,land,idx,digest):
    # Undercovered cards are sampled uniformly first. Fill remaining slots
    # uniformly from the rest, including already covered comparison cards.
    priority=[n for n in side if n in needs]
    chosen=rng.sample(priority,min(k,len(priority)))
    chosen+=rng.sample([n for n in side if n not in chosen],k-len(chosen))
    lands=[n for n in main if land(n)]
    others=[n for n in main if not land(n)]
    q=sum(land(n) for n in chosen)
    removed=rng.sample(lands,q)+rng.sample(others,k-q)
    deck=sorted((set(main)-set(removed))|set(chosen))
    return dict(id=idx,added=chosen,removed=removed,deck_sha256=digest(deck))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--batch',type=int,default=4)
    p.add_argument('--threshold',type=int,default=2)
    p.add_argument('--max-games',type=int,default=20000)
    p.add_argument('--seed',type=int,default=20261231)
    p.add_argument('--seed-start',type=int,default=400000)
    a=p.parse_args()
    if not 1<=a.workers<=32 or not 1<=a.batch<=32 or a.threshold<1 or a.max_games<1:p.error('invalid parameters')
    if not r.validate()['ready']:p.error('pool validation failed')
    a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False)
    main=list(r.base.engine.original_main);side=list(r.names);land=r.base.is_land
    k=min(swap_count(len(side)),len(main),len(side))
    if not k:p.error('empty pool')
    rng=random.Random(a.seed)
    counts={n:Counter() for n in side};outcomes=Counter();selections=[];blocks=[];total=0
    cfg=dict(status='running',bracket='B4',threshold=a.threshold,swaps=k,drawn_target=100,
      t4_target=40,workers=a.workers,batch=a.batch,max_games=a.max_games,selection_seed=a.seed,
      seed_index_start=a.seed_start,pool=side,pool_sha256=r.base.digest(side),
      main_sha256=r.base.digest(sorted(main)),land_count=sum(map(land,main)),gc_limits=False,
      method='reset blocks; prioritize undercovered cards uniformly, fill with random covered cards')
    r.base.write_json(a.out/'run.json',cfg)
    def needs():
        return {n for n in side if counts[n]['drawn']<100 or counts[n]['t4']<40}
    with (a.out/'games.jsonl').open('x',encoding='utf8') as f, Pool(a.workers) as pool:
      while needs() and total<a.max_games:
        v=select(main,side,k,needs(),rng,land,len(selections),r.base.digest)
        selections.append(v);draws=0;bg=0
        while draws<a.threshold*k and bg<300 and total<a.max_games:
          size=min(a.batch,300-bg,a.max_games-total)
          jobs=[('B4',v,a.seed_start+total+j) for j in range(size)]
          for g in pool.imap(r.base.engine.task,jobs,chunksize=1):
            total+=1;bg+=1;o=g['outcome'];outcomes[o]+=1
            f.write(json.dumps(g,ensure_ascii=False,separators=(',',':'))+'\n')
            if o not in ('win','loss','draw'):continue
            for n in v['added']:
              acc=g['access'].get(n)
              if acc and acc['origin'] in ('opening','normal','extra'):
                draws+=1;counts[n]['drawn']+=1
                if acc['turn']<=4:counts[n]['t4']+=1
          if outcomes['error']:break
        blocks.append(dict(id=v['id'],games=bg,mean_drawn=draws/k,
                           cap_hit=bg==300 and draws<a.threshold*k))
        if len(blocks)%50==0:
          print('blocks',len(blocks),'games',total,'remaining',len(needs()),flush=True)
        if outcomes['error']:break
    cfg.update(status='finished' if not needs() and not outcomes['error'] else 'incomplete',
      games_completed=total,outcomes=dict(outcomes),blocks=len(blocks),
      observation_counts={n:dict(c) for n,c in counts.items()},
      remaining=sorted(needs()),mean_block_drawn=statistics.mean(b['mean_drawn'] for b in blocks) if blocks else None)
    r.base.write_json(a.out/'selection.json',selections)
    r.base.write_json(a.out/'blocks.json',blocks)
    r.base.write_json(a.out/'run.json',cfg)
    print({k:cfg[k] for k in ('status','games_completed','outcomes','blocks','mean_block_drawn','remaining')},flush=True)
    if cfg['status']!='finished':raise SystemExit('Incomplete run; inspect run.json')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report_randomswap.py')),
      str(a.out),str(a.out/'report'),'--pool',str(r.ROOT/'projects/aragorn/accepted_exploratory_pool.json')],
      check=True,cwd=r.ROOT)
if __name__=='__main__':main()
