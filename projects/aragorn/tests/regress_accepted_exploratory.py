"""Regularised composition analysis for the accepted exploratory cohort.

Requires numpy and scipy. Estimates are relative associations, not isolated
causal effects. Bootstrap resamples whole variants to expose design instability.
"""
import argparse,csv,json,random
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.sparse import csr_matrix,hstack
import run_accepted_exploratory as r
from run_current import PLANS


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bootstrap',type=int,default=60)
    p.add_argument('--penalty',type=float,default=4)
    a=p.parse_args()
    if a.bootstrap<0 or a.penalty<=0:raise ValueError('Invalid model parameters')
    cfg=json.loads((a.run/'run.json').read_text())
    if cfg['status']!='finished' or cfg['pool_sha256']!=r.base.digest(r.names):
        raise ValueError('Incompatible cohort')
    vs=json.loads((a.run/'selection.json').read_text())
    main=set(r.base.engine.original_main)
    names=sorted(main|set(r.names))
    ni={n:i for i,n in enumerate(names)}
    designs={v['id']:((main-set(v['removed']))|set(v['added'])) for v in vs}
    weights=[v[0] for v in PLANS.values()]
    groups=defaultdict(lambda:[0,0]);excluded=Counter()
    seen=set()
    with (a.run/'games.jsonl').open() as f:
        for line in f:
            g=json.loads(line);out=g['outcome']
            if out not in ('win','loss','draw'):excluded[out]+=1;continue
            seed=g['seed'];q=seed-25100000
            if q<0 or q%8>=4:raise ValueError('Unexpected seed')
            j=(q//8)*4+q%8
            if seed in seen:raise ValueError('Repeated seed')
            seen.add(seed)
            pod=tuple(sorted(random.Random(26000000+j).choices(list(PLANS),weights=weights,k=3)))
            key=(g['variant'],seed%4,pod)
            groups[key][0]+=1;groups[key][1]+=out=='win'
    keys=list(groups)
    seats=sorted({k[1] for k in keys});pods=sorted({k[2] for k in keys})
    nuisance=[('seat',s) for s in seats[1:]]+[('pod',p) for p in pods[1:]]
    ui={x:len(names)+i for i,x in enumerate(nuisance)}
    rr=[];cc=[];vv=[]
    for row,(v,seat,pod) in enumerate(keys):
        deck=designs[v]
        for n in main^deck:
            rr.append(row);cc.append(ni[n]);vv.append(1 if n in deck else -1)
        for k in [('seat',seat),('pod',pod)]:
            if k in ui:rr.append(row);cc.append(ui[k]);vv.append(1)
    X=csr_matrix((vv,(rr,cc)),shape=(len(keys),len(names)+len(nuisance)),dtype=float)
    N=np.array([groups[k][0] for k in keys],float)
    W=np.array([groups[k][1] for k in keys],float)
    variant=np.array([k[0] for k in keys])
    def fit(multiplicity):
        n=N*multiplicity;w=W*multiplicity
        def objective(z):
            eta=z[0]+X@z[1:]
            loss=np.sum(n*np.logaddexp(0,eta)-w*eta)+a.penalty*np.dot(z[1:],z[1:])/2
            d=n*expit(eta)-w
            return loss,np.r_[d.sum(),X.T@d+a.penalty*z[1:]]
        opt=minimize(objective,np.zeros(X.shape[1]+1),jac=True,method='L-BFGS-B',
                     options={'maxiter':300,'ftol':1e-10})
        if not opt.success:raise RuntimeError(opt.message)
        return opt.x
    z=fit(np.ones(len(keys)))
    base=float(expit(z[0]))
    def effects(z):return 100*(expit(z[0]+z[1:1+len(names)])-expit(z[0]))
    eff=effects(z)
    rng=np.random.default_rng(20261227);samples=[]
    for _ in range(a.bootstrap):
        weights_v=rng.multinomial(len(vs),np.full(len(vs),1/len(vs)))
        samples.append(effects(fit(weights_v[variant])))
    low,high=np.percentile(samples,[2.5,97.5],axis=0) if samples else (np.full(len(names),np.nan),)*2
    varying=[i for i,n in enumerate(names) if any(n in v['removed'] or n in v['added'] for v in vs)]
    threshold=max(2.5*base,0.5*float(np.median(np.abs(eff[varying]))))
    out=[]
    for i,n in enumerate(names):
        var=sum((n in v['added'] or n in v['removed']) for v in vs)
        tag='Uncertain'
        if var and samples:
            if low[i]>threshold:tag='Strong'
            elif high[i]<-threshold:tag='Weak'
        out.append(dict(card=n,variant_changes=var,effect_pp=float(eff[i]) if var else None,
          relative_effect=float(eff[i]/(100*base)) if var else None,
          lo_pp=float(low[i]) if var and samples else None,hi_pp=float(high[i]) if var and samples else None,
          tag=tag if var else 'Unassessed'))
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'regression.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    (a.out/'regression.json').write_text(json.dumps(dict(reference_wr=base,penalty=a.penalty,
      threshold_pp=threshold,bootstrap=a.bootstrap,bootstrap_unit='variant',excluded=dict(excluded),
      valid=int(N.sum()),cards=out,limitations=[
      'Reference is model extrapolation; fixed-size swaps do not identify absolute card value.',
      'Variant bootstrap measures design stability, not causal confidence.',
      'Opponent mix and seat included. Interactions and pilot limitations remain.']),ensure_ascii=False,indent=2)+'\n')
    print('Regression complete',len(out),'cards',Counter(x['tag'] for x in out),'threshold',threshold)

if __name__=='__main__':main()
