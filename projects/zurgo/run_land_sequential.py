"""Checkpointed sequential land testing, with independent multi-swap holdouts."""
import argparse,gzip,hashlib,json,math,signal,time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import run_mana_matrix as e
from .mana_matrix_rules import ManaMatrixB4
from .review_mana import FETCH
from .run_b4_individual_grid import sha
from .run_b3_presence import is_land
from .review_adapter import submitted
from .sideboard_preflight import load_pool,check_selected_pool

ROOT=Path(__file__).resolve().parents[2]
POOL=ROOT/'projects/zurgo/experiments/mana-matrix'
PRIOR=ROOT/'projects/zurgo/results/2026-12-30-b4-mana-matrix'
PROTECTED=set(FETCH)|{'Blood Crypt','Godless Shrine','Sacred Foundry'}
EXCLUDED={'Badlands','Plateau','Scrubland'}
VALID={'win','loss','draw'}

class SafePilot(ManaMatrixB4):
    def intercept(self,i,why,targets):
        result=super().intercept(i,why,targets)
        return result or (why=='removal' and any(self.owner(x) is None for x in targets))

def init():
    e.init_worker()
    e.ManaMatrixB4=SafePilot

def dump(p,obj):
    q=p.with_suffix(p.suffix+'.tmp');q.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');q.replace(p)

def read(p):return json.loads(p.read_text())

def batch(job):
    deck,seed,start,stop=job
    signal.signal(signal.SIGALRM,e.alarm);e.SEED=seed
    result=[]
    for i in range(start,stop):
        r=e.attempt(deck,i)
        if r['outcome']=='error':raise RuntimeError(r.get('reason'))
        result.append(r['outcome'])
    return result

def reference(ex,deck,seed,n):
    size=n+150
    return [v for b in ex.map(batch,[(deck,seed,i,min(i+50,size)) for i in range(0,size,50)]) for v in b]

def evaluate(job):
    v,ref,seed,n=job
    signal.signal(signal.SIGALRM,e.alarm);e.SEED=seed
    d=[];wins=rw=limits=0
    for i,r in enumerate(ref):
        if r not in VALID:continue
        x=e.attempt(v['deck'],i)['outcome']
        if x=='error':raise RuntimeError('Variant error '+str(v['changes']))
        if x not in VALID:limits+=1;continue
        a=x=='win';b=r=='win';wins+=a;rw+=b;d.append(int(a)-int(b))
        if len(d)==n:break
    if len(d)!=n:raise RuntimeError('Insufficient valid pairs')
    m=sum(d)/n;se=math.sqrt(sum((x-m)**2 for x in d)/(n-1)/n)
    return dict(changes=v['changes'],hash=sha(v['deck']),n=n,wins=wins,reference_wins=rw,
        delta_pp=100*m,lo_pp=100*(m-1.96*se),hi_pp=100*(m+1.96*se),limits=limits)

def variants(deck,candidates,data,visited):
    cuts=list(dict.fromkeys(n for n in deck if is_land(n,data) and n not in PROTECTED))
    result=[]
    for inc in candidates:
        if inc in deck:continue
        for cut in cuts:
            d=deck.copy();d[d.index(cut)]=inc
            if sha(d) not in visited:
                result.append(dict(deck=d,changes=[dict(incoming=inc,outgoing=cut)]))
    return result

def process(ex,vs,ref,seed,n,path,deadline):
    rows=read(path) if path.exists() else []
    done={r['hash'] for r in rows}
    pending=[v for v in vs if sha(v['deck']) not in done]
    for j in range(0,len(pending),16):
        if time.monotonic()>deadline:break
        b=pending[j:j+16]
        rows.extend(ex.map(evaluate,[(v,ref,seed,n) for v in b]))
        dump(path,rows)
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--workers',type=int,default=2);ap.add_argument('--minutes',type=int,default=270)
    a=ap.parse_args();deadline=time.monotonic()+a.minutes*60
    check=check_selected_pool()
    if not check['ready']:raise RuntimeError(check)
    data,_=submitted();_,_,_,extra=load_pool();data.update(extra);data.update(read(POOL/'oracle.json'))
    orig=read(ROOT/'projects/zurgo/experiments/b4-36-retest-pool/list.json')['maindeck']
    candidates=[n for n in read(POOL/'pool.json')['lands'] if n not in EXCLUDED]
    assert len(candidates)==19
    assert read(PRIOR/'run.json')['baseline_hash']==sha(orig)
    for f,h in read(PRIOR/'run.json')['sources'].items():
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h, f
    a.out.mkdir(parents=True,exist_ok=True)
    manifest=dict(original_hash=sha(orig),candidates=candidates,protected=sorted(PROTECTED),
        excluded=sorted(EXCLUDED),screen_n=300,confirm_n=1000,
        rule='Independent paired 95% lower bound above zero; first confirmed in screen order')
    if (a.out/'manifest.json').exists():assert read(a.out/'manifest.json')==manifest
    else:dump(a.out/'manifest.json',manifest)
    sp=a.out/'state.json'
    state=read(sp) if sp.exists() else dict(deck=orig,accepted=[],visited=[sha(orig)],stage=0)
    if (a.out/'complete.json').exists():return
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init) as ex:
        while time.monotonic()<deadline:
            stage=state['stage'];deck=state['deck']
            folder=a.out/f'stage-{stage:02d}';folder.mkdir(exist_ok=True)
            vs=variants(deck,candidates,data,set(state['visited']))
            byhash={sha(v['deck']):v for v in vs}
            spath=folder/'screen.json'
            if stage==0 and not spath.exists():
                with gzip.open(PRIOR/'results.jsonl.gz','rt') as f:old=[json.loads(l) for l in f]
                lookup={(r['incoming'],r['outgoing']):r for r in old if r['group']=='land'}
                rows=[]
                for v in vs:
                    c=v['changes'][0];r=lookup[c['incoming'],c['outgoing']]
                    rows.append(dict(changes=v['changes'],hash=sha(v['deck']),n=300,
                        **{k:r[k] for k in ('wins','reference_wins','delta_pp','lo_pp','hi_pp')}))
                dump(spath,rows)
            elif stage>0:
                rp=folder/'screen_reference.json'
                ref=read(rp) if rp.exists() else reference(ex,deck,6200000000+stage*1000000,300)
                if not rp.exists():dump(rp,ref)
                rows=process(ex,vs,ref,6200000000+stage*1000000,300,spath,deadline)
                if len(rows)<len(vs):return
            rows=read(spath)
            ranked=sorted((r for r in rows if r['delta_pp']>0),
                key=lambda r:(-r['delta_pp'],-r['lo_pp'],str(r['changes'])))
            cp=folder/'confirm.json';rp=folder/'confirm_reference.json'
            seed=6300000000+stage*1000000
            ref=read(rp) if rp.exists() else reference(ex,deck,seed,1000)
            if not rp.exists():dump(rp,ref)
            done=read(cp) if cp.exists() else []
            lookup={r['hash']:r for r in done}
            accept=None
            for start in range(0,len(ranked),8):
                if time.monotonic()>=deadline:return
                b=ranked[start:start+8]
                pending=[r for r in b if r['hash'] not in lookup]
                if pending:
                    rr=list(ex.map(evaluate,[(byhash[r['hash']],ref,seed,1000) for r in pending]))
                    done.extend(rr);dump(cp,done);lookup.update({r['hash']:r for r in rr})
                accept=next((lookup[r['hash']] for r in b if lookup[r['hash']]['lo_pp']>0),None)
                if accept:break
            dump(folder/'decision.json',dict(stage=stage,screened=len(rows),
                 positive=len(ranked),confirmed=len(done),accepted=accept))
            if not accept:
                dump(a.out/'complete.json',dict(accepted=state['accepted'],final_deck=deck,
                     final_hash=sha(deck),reason='No independently confirmed positive single swap'))
                print('Complete single swaps',len(state['accepted']),flush=True);return
            state['accepted'].append(accept);state['deck']=byhash[accept['hash']]['deck']
            state['visited'].append(accept['hash']);state['stage']+=1;dump(sp,state)
            print('Accepted',accept['changes'],accept['delta_pp'],flush=True)
    print('Checkpoint saved',flush=True)
if __name__=='__main__':main()
