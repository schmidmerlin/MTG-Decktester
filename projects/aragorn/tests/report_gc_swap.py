"""Summarise balanced B4 GC replacements without treating limits as losses."""
import argparse, csv, gzip, json, math, sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from single_bracket_view import build

def wilson(w,n):
    if not n:return None,None,None
    z=1.95996398454;p=w/n;d=1+z*z/n
    mid=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*p,100*(mid-h),100*(mid+h)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--run',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((a.run/'run.json').read_text());sel=json.loads((a.run/'selection.json').read_text())
    pool=json.loads((ROOT/'projects/aragorn/gc_pool.json').read_text())
    gc={c['name']:c for c in pool['cards']}
    decktext=(ROOT/'projects/aragorn/deck.txt').read_text()
    cmd=decktext.split('[Commander]')[1].split('[Maindeck]')[0].strip().split('1 ',1)[1].strip()
    main=[x[2:] for x in decktext.split('[Maindeck]')[1].split('[Testboard]')[0].splitlines() if x.startswith('1 ')]
    names=list(dict.fromkeys([cmd,*main,*cfg['eligible']]))
    decks={-1:set(main)|{cmd}}
    for v in sel:decks[v['id']]=(set(main)-set(v['removed']))|set(v['added'])|{cmd}
    stats={n:defaultdict(Counter) for n in names}
    sources=defaultdict(Counter);ordinals=defaultdict(Counter)
    baseline={};pairs=defaultdict(list);outcomes=Counter();limits=Counter()
    with gzip.open(a.run/'games.jsonl.gz','rt',encoding='utf8') as f:
        for line in f:
            r=json.loads(line);vid=r['variant'];o=r['outcome'];outcomes[o]+=1
            if o not in ('win','loss','draw'):
                limits[r.get('route',o)]+=1
                continue
            w=int(o=='win')
            if vid==-1:baseline[r['seed']]=w
            else:
                v=sel[vid]
                if r['seed'] in baseline:pairs[(v['added'][0],v['removed'][0],v['slot'])].append(w-baseline[r['seed']])
            access={n:(ac,p) for n,ac,p in r['cards']}
            for n in decks[vid]:
                s=stats[n];s['overall']['n']+=1;s['overall']['w']+=w
                ac,p=access.get(n,(None,None))
                if p is not None:s['played']['n']+=1;s['played']['w']+=w
                if ac:
                    origin=ac['origin']
                    if origin in ('opening','normal','extra'):
                        s['drawn']['n']+=1;s['drawn']['w']+=w
                        if ac['turn']<=4:s['t4']['n']+=1;s['t4']['w']+=w
                    elif origin=='tutor':s['tutored']['n']+=1;s['tutored']['w']+=w
                    k=(n,origin,ac.get('source') or '')
                    sources[k]['n']+=1;sources[k]['w']+=w
                    if ac.get('ordinal') is not None:ordinals[(n,origin)][str(ac['ordinal'])]+=1
    def writecsv(name,rows):
        with (a.out/name).open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (ROOT/'projects/aragorn/results/2026-12-26-exploratory-get-lost/cards.csv').open(encoding='utf8') as f:
        categories={r['card']:r['category'] for r in csv.DictReader(f) if r['origin']!='Testboard'}
    def category(n):
        c=gc.get(n,{})
        if n in categories:return categories[n]
        typ=c.get('type_line','')
        if n==cmd:return 'Commander'
        if 'Land' in typ:return 'Land'
        if c.get('permanent_fast_mana'):return 'Mana/Ramp'
        if 'Creature' in typ:return 'Creature'
        if n in gc:return 'Game Changer'
        return 'Deck card'
    ranks={}
    for m in ('drawn','played','t4'):
        scores={n:Fraction(s[m]['w'],s[m]['n']) for n,s in stats.items() if s[m]['n']>=20}
        ranks[m]={n:1+sum(x>v for x in scores.values()) for n,v in scores.items()}
    rows=[]
    for n in names:
        row=dict(bracket='B4',card=n,origin='Commander' if n==cmd else 'Main' if n in main else 'GC candidate',
                 category=category(n))
        for m in ('overall','drawn','played','t4','tutored'):
            z=stats[n][m];wr,lo,hi=wilson(z['w'],z['n'])
            row.update({m+'_n':z['n'],m+'_wins':z['w'],m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
        for m in ranks:row[m+'_rank']=ranks[m].get(n)
        rr=[row[m+'_rank'] for m in ranks]
        row['rank_sum']=sum(rr) if all(v is not None for v in rr) else None
        row['coverage_target_met']=row['drawn_n']>=100 and row['t4_n']>=40
        rows.append(row)
    writecsv('cards.csv',rows)
    sr=[dict(bracket='B4',card=n,origin=o,source=s,n=c['n'],wins=c['w'],wr=100*c['w']/c['n'])
        for (n,o,s),c in sorted(sources.items())]
    writecsv('sources.csv',sr)
    def effect(ds):
        n=len(ds)
        if not n:return dict(n=0,delta_pp=None,lo=None,hi=None)
        avg=sum(ds)/n
        se=math.sqrt(sum((d-avg)**2 for d in ds)/(n-1)/n) if n>1 else None
        return dict(n=n,delta_pp=100*avg,lo=max(-100,100*(avg-1.96*se)) if se is not None else None,
                    hi=min(100,100*(avg+1.96*se)) if se is not None else None)
    detail=[dict(candidate=n,removed=o,slot=slot,**effect(ds))
            for (n,o,slot),ds in sorted(pairs.items())]
    writecsv('paired_slots.csv',detail)
    comparison=[]
    for n in cfg['ready']:
        ds=[d for (c,old,slot),vals in pairs.items() if c==n and slot< len(cfg['incumbents']) for d in vals]
        sixth=[d for (c,old,slot),vals in pairs.items() if c==n and slot>=len(cfg['incumbents']) for d in vals]
        entry=dict(card=n,gc_replacement=effect(ds),status='Tested')
        if sixth:entry['sixth_slot']=effect(sixth)
        comparison.append(entry)
    for n in cfg['pending']:
        comparison.append(dict(card=n,status='Pilot rules pending'))
    for n in cfg['incumbents']:
        comparison.append(dict(card=n,status='Reference GC'))
    summary=dict(outcomes=dict(outcomes),technical_limits=dict(limits),report_title='Aragorn · B4 GC swaps',
        description='Balanced one-for-one replacements of the six incumbent GCs. The card table pools the reference and tested variants. Pending cards have no measurements.',
        comparison=comparison,draw_ordinal_histograms=[dict(bracket='B4',card=n,origin=o,counts=dict(c)) for (n,o),c in sorted(ordinals.items())])
    (a.out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,separators=(',',':')))
    (a.out/'selection.json').write_text(json.dumps(sel,ensure_ascii=False,indent=2))
    (a.out/'run.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2))
    (a.out/'report.html').write_text(build(a.out,'B4'),encoding='utf8')
if __name__=='__main__':main()
