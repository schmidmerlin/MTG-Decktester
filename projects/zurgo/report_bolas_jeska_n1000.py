"""Standard report for the Zurgo B4 Bolas / Jeska build."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from .run_bolas_jeska_n1000 import ROOT,VALID,SWAPS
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
    assert len(games)==1000
    data,_=submitted();data.update(load_pool()[3])
    data.update(json.loads((ROOT/'projects/zurgo/experiments/b4-gc-explore/oracle.json').read_text()))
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
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',report_title='Zurgo B4 · Bolas / Jeska N1000',completed=len(games),wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(r['outcome'] for r in raw)),
        technical_limits=len(raw)-len(games),draw_denials=sum(r.get('draw_denials',0) for r in games),
        games_with_draw_denial=sum(r.get('draw_denials',0)>0 for r in games),
        description='36-land build with Bolas’s Citadel for Firebender Ascension and Jeska’s Will for Gravecrawler. Drawn/T4 include successful fetches, tutor draws are separate; Played includes tutor-to-board. Two swaps.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(type='fixed baseline',swaps=SWAPS,deck_sha256=m['deck_sha256']),indent=2)+'\n')
    (folder/'analysis.md').write_text(f"""# Zurgo B4 · Bolas / Jeska N1000

{wins}/{len(games)} Siege, {wr:.1f}% WR, Wilson 95% {lo:.1f}–{hi:.1f}%.
36-Länder-Liste mit Bolas’s Citadel für Firebender Ascension und Jeska’s Will für Gravecrawler. {len(raw)} Versuche,
{len(raw)-len(games)} technische oder Rundenlimits ausgeschlossen.

Der aktuelle TutorPilot und die Zurgo-spezifische Blockheuristik waren aktiv.
Die Heuristik protokollierte {summary['draw_denials']} vermiedene Blocks
in {summary['games_with_draw_denial']} Partien. Daraus folgt kein isolierter
Effekt auf die Siegquote. Ein Vergleich mit älteren Läufen ist wegen
weiterer Pilotänderungen unkontrolliert.

Drawn und T4 enthalten erfolgreiche Fetch-Ziele, Tutor Draw ist separat.
Played enthält direkte Tutor-to-Board-Effekte sowie tatsächlich gespielte
Karten. Die Kartenwerte beruhen ausschliesslich auf diesen 1'000 Spielen.
""")
    old=json.loads((ROOT/'projects/zurgo/results/2026-12-31-b4-zurgo-defense-n1000/summary.json').read_text())
    with (folder/'analysis.md').open('a',encoding='utf8') as f:
        f.write(f"\n## Historical comparison\n\nThe previous baseline recorded {old['wins']}/"
                f"{old['completed']} wins ({old['overall_wr']:.1f}%). The new build recorded "
                f"{wins}/{len(games)} ({wr:.1f}%), a difference of {wr-old['overall_wr']:+.1f} pp. "
                "The seeds and pilot/rules versions differ. Both swaps were made together, "
                "so the difference cannot be attributed to either individual card. "
                "Removing Gravecrawler changes sacrifice combo lines.\n\n"
                "| Card | Drawn wins/N | Played wins/N | T4 wins/N |\n"
                "|---|---:|---:|---:|\n")
        for r in rows:
            if r['card'] in SWAPS.values():
                f.write('| '+r['card']+' | '+' | '.join(
                    str(r[m+'_wins'])+'/'+str(r[m+'_n']) for m in ('drawn','played','t4'))+' |\n')
        f.write("\nCard win rates are conditional associations.\n")
    (folder/'report.html').write_text(render_run(folder,'B4','Zurgo B4 · Bolas / Jeska N1000'))
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
