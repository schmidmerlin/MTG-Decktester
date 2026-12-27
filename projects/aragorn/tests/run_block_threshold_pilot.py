"""Equal-budget pilot of mean natural-draw thresholds for full-pool swaps."""
import argparse,csv,gzip,json,statistics,sys
from collections import Counter,defaultdict
from multiprocessing import Pool
from pathlib import Path
import run_accepted_exploratory as r
from compact_randomswap import compact
from compare_rotating_exploratory import correlate

METRICS=('drawn','played','t4')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--games',type=int,default=1200)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--thresholds',type=int,nargs='+',default=[2,4,8,16])
    a=p.parse_args()
    if a.games<2 or not 1<=a.workers<=32 or min(a.thresholds)<1:p.error('invalid parameters')
    if not r.validate()['ready']:p.error('pool validation failed')
    a.out.mkdir(parents=True,exist_ok=False)
    maincards=r.base.engine.original_main;side=r.names
    k=min(10,len(maincards),len(side))
    names=[r.base.engine.common.cmd,*maincards,*side]
    summary=[]
    with Pool(a.workers) as workers:
      for threshold in a.thresholds:
        folder=a.out/str(threshold);folder.mkdir()
        counts={n:{m:[0,0] for m in METRICS} for n in names}
        halves=[{n:{m:[0,0] for m in METRICS} for n in side} for _ in range(2)]
        selections=[];blocks=[];outcomes=Counter();absent=Counter();total=0
        variants=r.base.sample_variants(maincards,side,k,a.games,20261230)
        with gzip.open(folder/'games.jsonl.gz','wt',encoding='utf8',compresslevel=5) as f:
          while total<a.games:
            v=next(variants);v['id']=len(selections);selections.append(v)
            deck=(set(maincards)-set(v['removed']))|set(v['added'])|{r.base.engine.common.cmd}
            added=set(v['added']);draws=0;bg=0
            # Batches limit overshoot while keeping worker processes busy.
            while draws<threshold*k and bg<300 and total<a.games:
              size=min(a.workers,300-bg,a.games-total)
              jobs=[('B4',v,200000+total+j) for j in range(size)]
              for g in workers.imap(r.base.engine.task,jobs,chunksize=1):
                total+=1;bg+=1;o=g['outcome'];outcomes[o]+=1
                f.write(json.dumps(compact(g),ensure_ascii=False,separators=(',',':'))+'\n')
                if o not in ('win','loss','draw'):continue
                win=int(o=='win');absent.update(v['removed'])
                for n in deck:
                  acc=g['access'].get(n);natural=bool(acc and acc['origin'] in ('opening','normal','extra'))
                  flags=(natural,g['records'][n]['played'] is not None,natural and acc['turn']<=4)
                  if n in added and natural:draws+=1
                  for m,yes in zip(METRICS,flags):
                    if yes:
                      counts[n][m][0]+=1;counts[n][m][1]+=win
                      if n in added:
                        h=halves[v['id']%2][n][m];h[0]+=1;h[1]+=win
            blocks.append(dict(id=v['id'],games=bg,mean_drawn=draws/k,cap_hit=bg==300 and draws<threshold*k))
        agreement={}
        for m in METRICS:
          scores=[{n:w/z for n in side for z,w in [h[n][m]] if z>=10} for h in halves]
          common=set(scores[0])&set(scores[1])
          agreement[m]=dict(common=len(common),rho=correlate(scores[0],scores[1]))
        coverage=sum(counts[n]['drawn'][0]>=100 and counts[n]['t4'][0]>=40 for n in side)
        row=dict(threshold=threshold,games=total,blocks=len(blocks),unique_decks=len({v['deck_sha256'] for v in selections}),
          mean_block_games=statistics.mean(b['games'] for b in blocks),
          mean_achieved_drawn=statistics.mean(b['mean_drawn'] for b in blocks),
          cap_hits=sum(b['cap_hit'] for b in blocks),outcomes=dict(outcomes),
          coverage_100_40=coverage,sideboard_size=len(side),
          min_drawn=min(counts[n]['drawn'][0] for n in side),
          min_t4=min(counts[n]['t4'][0] for n in side),
          main_never_removed=sum(absent[n]==0 for n in maincards),split_half_agreement=agreement)
        summary.append(row)
        for name,data in [('selection',selections),('blocks',blocks),('summary',row)]:
          (folder/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
        with (folder/'cards.csv').open('w',newline='') as f:
          w=csv.writer(f);w.writerow(['card','origin',*[m+'_'+s for m in METRICS for s in ('n','wins','wr')]])
          for n in names:
            w.writerow([n,'Testboard' if n in side else 'Main' if n in maincards else 'Commander',
              *[val for m in METRICS for z,win in [counts[n][m]] for val in (z,win,100*win/z if z else '')]])
        print(json.dumps(row),flush=True)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':main()
