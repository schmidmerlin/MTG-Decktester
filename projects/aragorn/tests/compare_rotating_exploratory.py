"""Compare adaptive sampling with the archived fixed B4 cohort.

A fixed subset is sampled evenly across variants to match the adaptive
attempt count. The remaining fixed games form an independent reference.
Agreement is descriptive, and the reference is not ground truth.
"""
import argparse,csv,html,json,random,statistics,sys
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction
import run_accepted_exploratory as r
sys.path.insert(0,str(r.ROOT/'tools'))
from single_bracket_view import build

METRICS=('drawn','played','t4')
def ranks(values):
    ordered=sorted(values,key=values.get);out={};i=0
    while i<len(ordered):
        j=i+1
        while j<len(ordered) and values[ordered[j]]==values[ordered[i]]:j+=1
        for n in ordered[i:j]:out[n]=(i+j-1)/2+1
        i=j
    return out

def correlate(a,b):
    common=sorted(set(a)&set(b))
    if len(common)<3:return None
    x=ranks({n:a[n] for n in common});y=ranks({n:b[n] for n in common})
    try:return statistics.correlation([x[n] for n in common],[y[n] for n in common])
    except statistics.StatisticsError:return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--adaptive',type=Path,required=True);p.add_argument('--fixed',type=Path,required=True)
    a=p.parse_args();out=a.adaptive/'comparison';out.mkdir(exist_ok=True)
    cfg=json.loads((a.adaptive/'run.json').read_text())
    fixed=json.loads((a.fixed/'run.json').read_text())
    if cfg['status']!='finished' or cfg['pool_sha256']!=fixed['pool_sha256']:raise ValueError('Incompatible cohort')
    names=[r.base.engine.common.cmd,*r.base.engine.original_main,*r.names]
    mainset=set(r.base.engine.original_main);cmd=r.base.engine.common.cmd
    def deck(v):return (mainset-set(v['removed']))|set(v['added'])|{cmd}
    def add(stats,g,cards):
        if g['outcome'] not in ('win','loss','draw'):return
        w=g['outcome']=='win'
        for n in cards:
            rec=g['records'][n];acc=g['access'].get(n)
            natural=acc and acc['origin'] in ('opening','normal','extra')
            for m,yes in [('drawn',natural),('played',rec['played'] is not None),
                          ('t4',natural and acc['turn']<=4)]:
                if yes:stats[n][m][0]+=1;stats[n][m][1]+=int(w)
    def empty():return {n:{m:[0,0] for m in METRICS} for n in names}
    adapt=empty();matched=empty();hold=empty()
    av=json.loads((a.adaptive/'selection.json').read_text());ad={v['id']:deck(v) for v in av}
    fv=json.loads((a.fixed/'selection.json').read_text());fd={v['id']:deck(v) for v in fv}
    context=Counter();absent=Counter();valid=0
    with (a.adaptive/'games.jsonl').open() as f:
        for line in f:
            g=json.loads(line);v=g['variant'];cards=ad[v];add(adapt,g,cards)
            if g['outcome'] in ('win','loss','draw'):
                valid+=1;context[v]+=1;absent.update(mainset-cards)
    # Fixed subset is independent of outcomes and balanced by variant.
    total=cfg['games_completed'];base,extra=divmod(total,len(fv))
    rng=random.Random(20261229);chosen={}
    for i,v in enumerate(fv):
        chosen[v['id']]=set(rng.sample(range(fixed['games_per_variant']),min(fixed['games_per_variant'],base+(i<extra))))
    index=Counter();fixed_valid=Counter()
    with (a.fixed/'games.jsonl').open() as f:
        for line in f:
            g=json.loads(line);v=g['variant'];j=index[v];index[v]+=1
            label='matched' if j in chosen[v] else 'holdout'
            fixed_valid[label]+=g['outcome'] in ('win','loss','draw')
            add(matched if label=='matched' else hold,g,fd[v])
    def scores(stats,m):
        return {n:Fraction(w,k) for n in names if (k:=stats[n][m][0])>=20
                for w in [stats[n][m][1]]}
    def ranksums(stats):
        rs=[ranks(scores(stats,m)) for m in METRICS]
        return {n:sum(x[n] for x in rs) for n in names if all(n in x for x in rs)}
    def width(k,w):
        if not k:return None
        z=1.95996398454;p=w/k
        return 200*z*((p*(1-p)/k+z*z/(4*k*k))**.5)/(1+z*z/k)
    rows=[]
    for n in names:
        row=dict(card=n,origin='Commander' if n==cmd else 'Main' if n in mainset else 'Testboard',
                 adaptive_absent_games=absent[n])
        for label,st in [('adaptive',adapt),('fixed_matched',matched),('fixed_holdout',hold)]:
            for m in METRICS:
                k,w=st[n][m];row[label+'_'+m+'_n']=k
                row[label+'_'+m+'_wr']=100*w/k if k else None
                row[label+'_'+m+'_ci_width']=width(k,w)
        rows.append(row)
    with (out/'cards_comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    agreement={}
    for origin,pool in [('All',set(names)-{cmd}),('Testboard',set(r.names)),('Main',mainset)]:
        agreement[origin]={}
        for m in (*METRICS,'rank_sum'):
            def vals(st):
                d=ranksums(st) if m=='rank_sum' else scores(st,m)
                return {n:v for n,v in d.items() if n in pool}
            x,y,z=vals(adapt),vals(matched),vals(hold)
            common=set(x)&set(y)&set(z)
            agreement[origin][m]=dict(common=len(common),
                adaptive_vs_holdout=correlate({n:x[n] for n in common},{n:z[n] for n in common}),
                fixed_matched_vs_holdout=correlate({n:y[n] for n in common},{n:z[n] for n in common}))
    def coverage(st,pool):
        return sum(st[n]['drawn'][0]>=100 and st[n]['t4'][0]>=40 for n in pool)
    summary=dict(adaptive_attempts=cfg['games_completed'],adaptive_valid=valid,
       fixed_full_attempts=fixed['games_completed'],fixed_matched_valid=fixed_valid['matched'],
       fixed_holdout_valid=fixed_valid['holdout'],adaptive_deck_states=len({v['deck_sha256'] for v in av}),
       adaptive_played_states=len({v['deck_sha256'] for v in av if v['id'] in context}),fixed_variants=len(fd),
       adaptive_coverage=coverage(adapt,r.names),fixed_matched_coverage=coverage(matched,r.names),
       pool_size=len(r.names),agreement=agreement,
       notes=['Coverage targets are Drawn 100 and T4 40.',
       'Fixed matched subset and fixed holdout use disjoint games.',
       'Spearman correlations use cards with N >= 20 in the relevant metric.',
       'Holdout is a noisy reference, not ground truth. Rank sum is lower-is-better.',
       'Adaptive in-flight games can exceed the visit target. No outcomes drive selection.',
       'Mainboard removal exposure is recorded but is not a stopping criterion.'])
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    # Focused report uses the same inspect panel and metrics as the previous run.
    rp=a.adaptive/'report'
    sp=rp/'summary.json';s=json.loads(sp.read_text());s.update(report_title='Aragorn · B4 rotating exploratory swaps',
       description='Cards rotate after 3–4 natural draws per visit. Cumulative results determine retirement. '
       'Original maindeck slots are independently resampled. In-flight games retain their starting deck.')
    sp.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')))
    page=build(rp,'B4')
    text=html.escape(json.dumps({k:v for k,v in summary.items() if k!='agreement'},indent=2))
    cells=''.join('<tr><td>'+html.escape(origin)+'</td><td>'+metric+'</td><td>'+str(v['adaptive_vs_holdout'])+'</td><td>'+str(v['fixed_matched_vs_holdout'])+'</td></tr>'
       for origin,metrics in agreement.items() for metric,v in metrics.items())
    section='<h2>Sampling comparison</h2><p><a href="comparison/cards_comparison.csv">Per-card comparison CSV</a> · <a href="comparison/summary.json">Comparison summary</a></p><pre>'+text+'</pre><table><tr><th>Pool</th><th>Metric</th><th>Rotating vs holdout</th><th>Fixed matched vs holdout</th></tr>'+cells+'</table><p>Spearman agreement with a noisy independent fixed holdout. Higher is more consistent. These are not measures of causal accuracy.</p>'
    page=page.replace('</body>',section+'</body>')
    (rp/'report.html').write_text(page,encoding='utf8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
