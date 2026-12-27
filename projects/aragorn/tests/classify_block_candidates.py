"""Regularised composition analysis for the accepted exploratory cohort.

Requires numpy and scipy. Estimates are relative associations, not isolated
causal effects. Bootstrap resamples whole variants to expose design instability.
"""
import argparse,csv,json,random,statistics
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
    p.add_argument('--bootstrap',type=int,default=300)
    p.add_argument('--cards',type=Path,required=True)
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

    if a.bootstrap<100:raise ValueError('At least 100 bootstrap repeats required')
    z=fit(np.ones(len(keys)));base=float(expit(z[0]))
    def effects(z):return 100*(expit(z[0]+z[1:1+len(names)])-expit(z[0]))
    eff=effects(z)
    rng=np.random.default_rng(20261227);samples=[]
    for _ in range(a.bootstrap):
        weights_v=rng.multinomial(len(vs),np.full(len(vs),1/len(vs)))
        samples.append(fit(weights_v[variant]))
    samples=np.array(samples)
    es=np.array([effects(s) for s in samples])
    changed=Counter(n for v in vs for n in v['removed']+v['added'])
    absent=Counter()
    for (v,seat,pod),(num,win) in groups.items():
        for n in main-designs[v]:absent[n]+=num
    varying=[i for i,n in enumerate(names) if changed[n]]
    threshold=max(2.5*base,0.5*float(np.median(np.abs(eff[varying]))))
    with a.cards.open(newline='') as f:source={x['card']:x for x in csv.DictReader(f)}
    metrics=('drawn','played','t4')
    med={m:statistics.median(float(source[n][m+'_wr']) for n in names
          if source[n].get(m+'_wr') and int(source[n]['drawn_n'])>=100
          and int(source[n]['t4_n'])>=40) for m in metrics}
    rows=[];gates={}
    for i,n in enumerate(names):
        c=source[n];origin='Main' if n in main else 'Testboard'
        coverage=int(c['drawn_n'])>=100 and int(c['t4_n'])>=40
        gate=coverage and changed[n]>=20 and (origin!='Main' or absent[n]>=100)
        gates[n]=gate
        lo90,hi90=np.percentile(es[:,i],[5,95])
        lo95,hi95=np.percentile(es[:,i],[2.5,97.5])
        lo,hi=(lo95,hi95) if origin=='Main' else (lo90,hi90)
        tag='Unassessed' if not gate else 'Strong' if lo>threshold else 'Weak' if hi < -threshold else 'Uncertain'
        above=[m for m in metrics if c.get(m+'_lo') and float(c[m+'_lo'])>med[m]]
        below=[m for m in metrics if c.get(m+'_hi') and float(c[m+'_hi'])<med[m]]
        row=dict(card=n,origin=origin,tag=tag,effect_pp=float(eff[i]) if changed[n] else None,
          lo90=float(lo90) if changed[n] else None,hi90=float(hi90) if changed[n] else None,
          lo95=float(lo95) if changed[n] else None,hi95=float(hi95) if changed[n] else None,
          changed_blocks=changed[n],absent_games=absent[n] if origin=='Main' else None,
          coverage_met=coverage,evidence_gate=gate,metric_review='Yes' if above and below else 'No',
          above_metric_medians='|'.join(above),below_metric_medians='|'.join(below))
        for m in metrics:
            row[m+'_n']=int(c[m+'_n']);row[m+'_wr']=float(c[m+'_wr']) if c[m+'_wr'] else None
        rows.append(row)
    # Joint bootstrap contrasts are exploratory shortlists, not approved swaps.
    pairs=[];lookup={x['card']:x for x in rows}
    for new in r.names:
      if not gates[new]:continue
      for old in sorted(main):
        if not gates[old]:continue
        i,j=ni[new],ni[old]
        delta=100*(expit(samples[:,0]+samples[:,1+i]-samples[:,1+j])-expit(samples[:,0]))
        point=100*(expit(z[0]+z[1+i]-z[1+j])-expit(z[0]))
        lo90,hi90=np.percentile(delta,[5,95]);lo95,hi95=np.percentile(delta,[2.5,97.5])
        if lo90>threshold:
          pairs.append(dict(in_card=new,out_card=old,delta_pp=float(point),lo90=float(lo90),
              hi90=float(hi90),lo95=float(lo95),hi95=float(hi95),
              out_evidence=bool(lo95>threshold and lookup[old]['tag']=='Weak')))
    a.out.mkdir(parents=True,exist_ok=False)
    def write(name,items):
      if items:
        with (a.out/name).open('w',newline='') as f:
          w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
    write('classification.csv',rows);write('shortlist.csv',pairs)
    meta=dict(reference_wr=base,threshold_pp=threshold,bootstrap=a.bootstrap,penalty=a.penalty,
      metric_medians=med,valid=int(N.sum()),tags=dict(Counter(x['tag'] for x in rows)),
      by_origin={o:dict(Counter(x['tag'] for x in rows if x['origin']==o)) for o in ('Main','Testboard')},
      pair_candidates=len(pairs),out_evidence_pairs=sum(x['out_evidence'] for x in pairs),
      limitations=['Intervals measure variant bootstrap stability, not causal confidence.',
      'Adaptive selection and multiple comparisons can inflate apparent evidence.',
      'Metric review compares conditional WR intervals with pooled metric medians; it is descriptive.',
      'Tags are provisional and no deck changes are approved.'])
    (a.out/'summary.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps(meta),flush=True)

if __name__=='__main__':main()
