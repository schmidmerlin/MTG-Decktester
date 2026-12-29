"""Fresh paired B4 matrix: prior B4 selections plus B3 additions, without GCs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
from pathlib import Path

from .run_b4_individual_grid import ROOT, play, sha, sources, write, VALID
from .run_b3_presence import is_land
from .review_adapter import submitted
from .sideboard_preflight import load_pool, check_selected_pool

SEED=4400000000
N=300


def read_cards(folder):
    with (ROOT/'projects/zurgo/results'/folder/'cards.csv').open(encoding='utf8',newline='') as f:
        return {r['card']:r for r in csv.DictReader(f)}


def selection():
    prior=json.loads((ROOT/'projects/zurgo/results/2026-12-29-b4-individual-grid/run.json').read_text())
    b3=read_cards('2026-12-29-b3-presence')
    first,ret=(read_cards(x) for x in ('n300-b3','n300-retest-b3'))
    data,z=submitted()
    gc={c['name'] for c in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
    board=[n for n,r in b3.items() if r['origin']=='Sideboard']
    def rank(key):
        return {n:i for i,n in enumerate(sorted(board,key=lambda n:(-float(b3[n][key]),n)),1)}
    rd,rw=rank('delta'),rank('drawn_wr')
    b3_in=sorted(board,key=lambda n:(rd[n]+rw[n],rd[n],n))[:20]
    def wr(n,k):
        N=int(first[n][k+'_n'])+int(ret[n][k+'_n'])
        return (int(first[n][k+'_wins'])+int(ret[n][k+'_wins']))/N if N else 1
    main=[n for n in z['Maindeck'] if not is_land(n,data)]
    b3_out=sorted(main,key=lambda n:(wr(n,'drawn'),wr(n,'t4'),n))[:20]
    old_in=list(prior['selection']['incoming'])
    old_out=list(prior['selection']['outgoing'])
    inc=[n for n in dict.fromkeys(old_in+b3_in) if n not in gc]
    exc=[n for n in dict.fromkeys(old_out+b3_out) if n not in gc]
    assert set(inc)<=set(board) and set(exc)<=set(main)
    return inc,exc,dict(b4_in=old_in,b4_out=old_out,b3_in=b3_in,b3_out=b3_out,
        incoming=inc,outgoing=exc,excluded_game_changers=sorted((set(old_in+old_out+b3_in+b3_out))&gc),
        b3_in_rule='Equal rank sum of presence delta and Drawn WR, delta tiebreak',
        b3_out_rule='Lowest pooled historical Drawn WR, T4 tiebreak',
        gc_snapshot='projects/aragorn/gc_pool.json')


def run(out,workers,plan):
    check=check_selected_pool()
    if not check['ready']:raise ValueError(check)
    inc,exc,basis=selection()
    zones,board,_,extra=load_pool()
    main=zones['Maindeck']
    gc={c['name']:c for c in json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())['cards']}
    variants=[dict(id='baseline',maindeck=main,sha256=sha(main))]
    for i,a in enumerate(inc):
        for j,b in enumerate(exc):
            deck=[a if n==b else n for n in main]
            assert len(deck)==99 and deck.count(a)==1 and b not in deck
            assert sum(n in gc for n in deck+zones['Commander'])<=6
            assert sum(n in gc and gc[n]['permanent_fast_mana'] for n in deck)<=3
            variants.append(dict(id=f'{i:02d}-{j:02d}',**{'in':a,'out':b},maindeck=deck,sha256=sha(deck)))
    print(f'{len(inc)} incoming x {len(exc)} outgoing = {len(variants)-1} swaps',flush=True)
    if plan:
        print(json.dumps(basis,ensure_ascii=False,indent=2));return
    out.mkdir(parents=True,exist_ok=False)
    input_paths=['projects/zurgo/results/2026-12-29-b4-individual-grid/run.json',
        'projects/zurgo/results/2026-12-29-b3-presence/cards.csv',
        'projects/zurgo/results/n300-b3/cards.csv','projects/zurgo/results/n300-retest-b3/cards.csv',
        'projects/aragorn/gc_pool.json']
    fingerprints={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in input_paths}
    write(out/'run.json',dict(bracket='B4',games_per_variant=N,seed=SEED,selection=basis,
        sources=sources(),selection_sources=fingerprints,preflight=check,board_limit=300,
        timeout=15,seats='index modulo 4',method='Fresh full paired matrix, shared reference'))
    write(out/'variants.json',variants)
    seeds=[(SEED+i,i%4) for i in range(N)]
    tasks=[(v,seeds[j:j+10]) for v in variants for j in range(0,N,10)]
    with ProcessPoolExecutor(max_workers=workers) as ex,(out/'games.jsonl').open('x') as log:
        for count,((v,_),rows) in enumerate(zip(tasks,ex.map(play,[t[0] for t in tasks],[t[1] for t in tasks],chunksize=1)),1):
            for row in rows:
                log.write(json.dumps(dict(variant=v['id'],**row))+'\n')
                if row['outcome']=='error':
                    log.flush();raise RuntimeError(f"Game error {v['id']}: {row['error']}")
            if count%30==0:
                log.flush();print('variants',count//30,'/',len(variants),flush=True)
    write(out/'complete.json',dict(variants=len(variants),attempts=len(variants)*N))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path('/tmp/zurgo-b4-expanded'))
    p.add_argument('--workers',type=int,default=8);p.add_argument('--plan',action='store_true')
    a=p.parse_args();run(a.out,a.workers,a.plan)

if __name__=='__main__':main()
