"""Full-deck report for the Zurgo B4 Zulaport-for-Warren retest."""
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
    summary=dict(metric_schema='tutor-draw-separate-board-played-v2',report_title='Zurgo B4 · Zulaport N500',completed=len(games),wins=wins,
        overall_wr=wr,overall_lo=lo,overall_hi=hi,outcomes=dict(Counter(r['outcome'] for r in raw)),
        technical_limits=len(raw)-len(games),draw_denials=sum(r.get('draw_denials',0) for r in games),
        games_with_draw_denial=sum(r.get('draw_denials',0)>0 for r in games),
        description='Current 36-land build with Zulaport Cutthroat replacing Warren Soultrader. Updated attack and Greaves pilot. Drawn/T4 include successful fetches; tutor draws are separate.')
    (folder/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(dict(type='one-for-one',out='Warren Soultrader',incoming='Zulaport Cutthroat',deck_sha256=m['deck_sha256']),indent=2)+'\n')
    (folder/'analysis.md').write_text(f"""# Zurgo B4 · Zulaport N500

{wins}/{len(games)} Siege, {wr:.1f}% WR, Wilson 95% {lo:.1f}–{hi:.1f}%.
Aktuelle Liste mit Zulaport statt Warren, 36 Länder, keine weiteren Swaps. {len(raw)} Versuche,
{len(raw)-len(games)} technische oder Rundenlimits ausgeschlossen.

Der TutorPilot und die Zurgo-Blockheuristik waren aktiv.
Die Heuristik protokollierte {summary['draw_denials']} vermiedene Blocks
in {summary['games_with_draw_denial']} Partien.

Drawn und T4 enthalten erfolgreiche Fetch-Ziele, Tutor Draw ist separat.
Played enthält direkte Tutor-to-Board-Effekte sowie tatsächlich gespielte
Karten. Die Kartenwerte beruhen ausschliesslich auf diesen 500 Spielen.
""")
    from html import escape
    eligible=sorted((r for r in rows if r['category'] not in ('Land','Commander')
        and r['drawn_n']>=20),key=lambda r:(r['drawn_wr'], -r['drawn_n'],r['card']))
    weakest=eligible[:10]
    write_csv(folder/'weakest.csv',weakest)
    lines=['| Card | Drawn wins / N | Drawn WR | Played WR | T4 WR |',
           '|---|---:|---:|---:|---:|']
    for r in weakest:
        def pct(metric):
            return f"{r[metric+'_wr']:.1f}%" if r[metric+'_n'] else '—'
        lines.append(f"| {r['card']} | {r['drawn_wins']}/{r['drawn_n']} | {pct('drawn')} | {pct('played')} | {pct('t4')} |")
    with (folder/'analysis.md').open('a') as f:
        f.write('\n## Lowest Drawn WR nonlands\n\n'+'\n'.join(lines)+
            '\n\nConditional rates are descriptive. Check role and sample size before cutting. '
            'No further swaps are approved.\n')
    page=render_run(folder,'B4','Zurgo B4 · Zulaport N500')
    section='<section><h2>Lowest Drawn WR nonlands</h2><p>At least 20 drawn games. Commander and lands excluded. These are candidates for review.</p><table><thead><tr><th>Card</th><th>Drawn wins/N</th><th>Drawn WR</th><th>Played WR</th><th>T4 WR</th></tr></thead><tbody>'
    for r in weakest:
        def fmt(metric):
            return f"{r[metric+'_wr']:.1f}%" if r[metric+'_n'] else '—'
        section+='<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in [
            r['card'],f"{r['drawn_wins']}/{r['drawn_n']}",fmt('drawn'),fmt('played'),fmt('t4')])+'</tr>'
    section+='</tbody></table><p><a href="weakest.csv">Weakest cards CSV</a></p></section>'
    (folder/'report.html').write_text(page.replace('</h1>','</h1>'+section,1))
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
