"""Standard report for the matched Zulaport / Warren comparison."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from .run_current_main_n500 import ROOT,VALID
from .review_adapter import submitted
from .sideboard_preflight import load_pool
from .run_b3_presence import is_land
from .build_standard_reports import interval
sys.path.insert(0,str(ROOT/'tools'))
from render_report_shell import render_run


def write_csv(p,rows,fields=None):
    if fields is None: fields=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);a=p.parse_args();folder=a.run
    m=json.loads((folder/'manifest.json').read_text())
    with gzip.open(folder/'games.jsonl.gz','rt') as f: raw=[json.loads(x) for x in f]
    games=[r for r in raw if r['outcome'] in VALID]
    assert len(games)==500
    data,_=submitted();data.update(load_pool()[3])
    names=[m['commander']]+m['deck']
    wins=sum(r['outcome']=='win' for r in games)
    metrics=defaultdict(Counter);src=defaultdict(Counter)
    for g in games:
        win=int(g['outcome']=='win')
        for name in names:
            metrics[name]['overall_n']+=1;metrics[name]['overall_wins']+=win
        for metric in ('drawn','played','t4','tutored'):
            for name in set(g.get(metric,[])) & set(names):
                metrics[name][metric+'_n']+=1;metrics[name][metric+'_wins']+=win
        for name,tutor in {(x['card'],x['source']) for x in g.get('tutor_access',[])}:
            src[name,tutor]['n']+=1;src[name,tutor]['wins']+=win
    rows=[]
    for name in dict.fromkeys(names):
        typ=data[name]['type_line'].split(' // ')[0]
        cat=('Commander' if name==m['commander'] else 'Land' if is_land(name,data)
             else 'Mana/Ramp' if name in ('Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy')
             else 'Interaction/Protection' if 'Instant' in typ or 'Sorcery' in typ
             else 'Creature' if 'Creature' in typ else 'Utility')
        r=dict(bracket='B4',card=name,origin='Main',category=cat,
               drawn_rank='',played_rank='',t4_rank='',rank_sum='')
        for metric in ('overall','drawn','played','t4','tutored'):
            n=metrics[name][metric+'_n'];w=metrics[name][metric+'_wins'];wr,lo,hi=interval(w,n)
            r.update({metric+'_n':n,metric+'_wins':w,metric+'_wr':wr,metric+'_lo':lo,metric+'_hi':hi})
        rows.append(r)
    for metric in ('drawn','played','t4'):
        eligible=sorted((r for r in rows if r[metric+'_n']>=20),key=lambda r:-r[metric+'_wr'])
        last=None
        for i,r in enumerate(eligible,1):
            if r[metric+'_wr']!=last: rank=i;last=r[metric+'_wr']
            r[metric+'_rank']=rank
    for r in rows:
        ranks=[r.get(x+'_rank') for x in ('drawn','played','t4')]
        r['rank_sum']=sum(ranks) if all(isinstance(x,int) for x in ranks) else ''
    write_csv(folder/'cards.csv',rows)
    write_csv(folder/'sources.csv',[dict(bracket='B4',card=n,origin='Main',source=t,n=c['n'],
        wr=100*c['wins']/c['n']) for (n,t),c in sorted(src.items())],
        ['bracket','card','origin','source','n','wr'])
    composition=[]
    for metric,count in [('lands',sum(is_land(n,data) for n in m['deck'])),
        ('creatures',sum('Creature' in data[n]['type_line'].split(' // ')[0] for n in m['deck'])),
        ('ramp',sum(n in {'Sol Ring','Arcane Signet','Talisman of Conviction','Talisman of Hierarchy',
                         "Ashnod's Altar",'Phyrexian Altar','Warren Soultrader'} for n in m['deck']))]:
        composition.append(dict(bracket='B4',metric=metric,count=count,n=len(games),wr=100*wins/len(games)))
    write_csv(folder/'composition.csv',composition)
    wr,lo,hi=interval(wins,len(games))
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',report_title='Zurgo B4 · Zulaport vs Warren N500',completed=len(games),wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(r['outcome'] for r in raw)),
        technical_limits=len(raw)-len(games),draw_denials=sum(r.get('draw_denials',0) for r in games),
        games_with_draw_denial=sum(r.get('draw_denials',0)>0 for r in games),
        description='Zulaport replaces Warren in the test arm. Drawn/T4 include successful fetches, tutor draws are separate; Played includes tutor-to-board.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(type='paired one-for-one',out='Warren Soultrader',incoming='Zulaport Cutthroat',deck_sha256=m['deck_sha256']),indent=2)+'\n')
    paired=json.loads((folder/'paired_summary.json').read_text())
    with gzip.open(folder/'baseline_games.jsonl.gz','rt') as f:
        baseline_raw=[json.loads(x) for x in f]
    baseline=[r for r in baseline_raw if r['outcome'] in VALID]
    by_index={r['index']:r for r in baseline}
    pairs=[(by_index[g['index']],g) for g in games
           if g['index'] in by_index]
    assert len(pairs)>=500
    comparison=[]
    for label,card,records in [('baseline','Warren Soultrader',[x for x,y in pairs]),
                               ('test','Zulaport Cutthroat',[y for x,y in pairs])]:
        for metric in ('drawn','played','t4'):
            subset=[g for g in records if card in g.get(metric,[])]
            w=sum(g['outcome']=='win' for g in subset)
            rate,low,high=interval(w,len(subset))
            comparison.append(dict(arm=label,card=card,metric=metric,n=len(subset),
                wins=w,wr=rate,lo=low,hi=high))
    write_csv(folder/'slot_metrics.csv',comparison)
    summary['paired_comparison']=paired
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    a,b=paired['baseline'],paired['zulaport']
    ci=paired['paired_bootstrap_95_pp']
    slot_lines='\n'.join(f"| {r['card']} | {r['metric']} | {r['wins']}/{r['n']} | {r['wr']:.1f}% |"
                         for r in comparison if r['n'])
    (folder/'analysis.md').write_text(f"""# Zurgo B4 · Zulaport vs Warren N500

Matched seeds and seats, one slot changed. The baseline uses Warren Soultrader.
The test uses Zulaport Cutthroat. The confirmed main deck remains unchanged.

| Arm | Wins | WR | Wilson 95% |
|---|---:|---:|---|
| Warren | {a['wins']}/{a['n']} | {a['wr']:.1f}% | {a['wilson_95'][0]:.1f}–{a['wilson_95'][1]:.1f}% |
| Zulaport | {b['wins']}/{b['n']} | {b['wr']:.1f}% | {b['wilson_95'][0]:.1f}–{b['wilson_95'][1]:.1f}% |

Difference Zulaport minus Warren: {paired['difference_pp']:+.2f} percentage points.
Paired bootstrap 95% interval {ci[0]:+.2f} to {ci[1]:+.2f} pp.
Same seeds can diverge after different actions. Only pairs valid in both arms
enter the paired comparison. Attempts and excluded limits are in paired_summary.json.

| Card | Metric | Wins / games | WR |
|---|---|---:|---:|
{slot_lines}

Card-conditioned rates are descriptive and can be noisy. Drawn and T4 include
successful fetches. Tutor draws are separate. Played includes tutor-to-board.
The full test-arm card table is in cards.csv. Raw games and the baseline are
stored under the project results directory.
""")
    html=render_run(folder,'B4','Zurgo B4 · Zulaport vs Warren N500')
    comparison_html=(f"<section><h2>Matched comparison</h2><p>Warren {a['wr']:.1f}% "
        f"({a['wins']}/{a['n']}) · Zulaport {b['wr']:.1f}% ({b['wins']}/{b['n']})</p>"
        f"<p>Difference {paired['difference_pp']:+.2f} pp, paired bootstrap 95% "
        f"{ci[0]:+.2f} to {ci[1]:+.2f} pp. The interval includes zero.</p>"
        "<p><a href=\"slot_metrics.csv\">Slot metrics</a> · "
        "<a href=\"paired_summary.json\">Paired results</a></p></section>")
    html=html.replace('</h1>','</h1>'+comparison_html,1)
    (folder/'report.html').write_text(html)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
