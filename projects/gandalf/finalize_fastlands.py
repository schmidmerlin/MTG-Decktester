"""Reconcile and publish the existing bounded fastland run without new games."""
import argparse
import csv
import gzip
import json
from pathlib import Path
from html import escape
from .run_fastland_swaps import PAIRS, spec, replace, paired, export_arm, deckhash

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--raw',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    arms={}
    with gzip.open(a.raw/'games.jsonl.gz','rt') as f:
        for line in f:
            r=json.loads(line);arms.setdefault(r.pop('arm'),[]).append(r)
    deck,*_=spec()
    result=json.loads((a.raw/'comparison.json').read_text())
    result['comparisons']=[]
    for j,(out,inc) in enumerate(PAIRS,1):
        arm='swap'+str(j)
        result['comparisons'].append(dict(out=out,incoming=inc,arm=arm,**paired(arms['alpha'],arms[arm])))
    assert not any(x['decision']=='provisional' for x in result['comparisons'])
    assert not result['selected'] and not result['conditional_approval']
    result['reference_deck']=deck
    result['arm_deck_sha256']={k:deckhash(deck if k=='alpha' else replace(deck,[PAIRS[int(k[-1])-1]])) for k in arms}
    result['actual_games']=sum(map(len,arms.values()))
    result['decision_note']='Alpha unchanged. Combination validation not run because no candidate passed.'
    (a.out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    for arm,rows in arms.items():
        d=deck if arm=='alpha' else replace(deck,[PAIRS[int(arm[-1])-1]])
        export_arm(a.out/arm,d,rows,'Gandalf B3 · '+arm)
    prior=Path(__file__).resolve().parents[2]/'docs/reports/gandalf/alpha-random-b3-300/cards.csv'
    with prior.open() as f:old={r['card']:r for r in csv.DictReader(f)}
    mdcs=['Sea Gate Restoration','Sink into Stupor','Valakut Awakening']
    mdfc=[dict(card=n,**{m:dict(wr=float(old[n][m+'_wr']),n=int(old[n][m+'_n']))
                           for m in ('drawn','played','t4')}) for n in mdcs]
    (a.out/'mdfc.json').write_text(json.dumps(dict(cohort='Alpha B3 random 2+1',cards=mdfc),indent=2)+'\n')
    body=[]
    for c in result['comparisons']:
        body.append('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in
          [c['out'],c['incoming'],f"{c['reference_wins']}/{c['valid_pairs']}",
           f"{c['variant_wins']}/{c['valid_pairs']}",f"{c['delta_pp']:+.2f}",
           f"[{c['lo_pp']:+.2f}, {c['hi_pp']:+.2f}]",c['decision']])+
           f'<td><a href="{c["arm"]}/report.html">Cards</a></td></tr>')
    mr=[]
    for r in mdfc:
        mr.append('<tr><td>'+escape(r['card'])+'</td>'+''.join(
          f"<td>{r[m]['wr']:.1f}% ({r[m]['n']})</td>" for m in ('drawn','played','t4'))+'</tr>')
    page='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Gandalf B3 Fastlands</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:16px system-ui;color:#17202a;margin:24px}table{border-collapse:collapse}td,th{border:1px solid #bbc3cc;padding:8px}th{background:#263849;color:white}p{max-width:1000px}</style>
<h1>Gandalf · B3 Fastlands</h1><p>Alpha bleibt unverändert. Hall of Echoes ist geschützt. 1’200 Partien, drei Einzelwechsel gegen dieselbe Referenz mit gepaarten Seeds. Je Arm 300 Spiele, 299 gültige Paare.</p>
<table><thead><tr><th>OUT</th><th>IN</th><th>Alpha Siege</th><th>Variante Siege</th><th>Δ pp</th><th>95% Intervall pp</th><th>Entscheid</th><th>Report</th></tr></thead><tbody>'''+''.join(body)+'''</tbody></table>
<p>Übernahme nur bei mindestens +1 Prozentpunkt und unterer Intervallgrenze über −3 Prozentpunkten. Kein Kandidat erfüllte die Regel. Deshalb keine Kombinationsprüfung. Limits paarweise ausgeschlossen, Remis zählen als Nicht-Siege.</p>
<p><a href="alpha/report.html">Alpha-Kartenwerte</a> · <a href="comparison.json">Vergleichsdaten</a> · <a href="mdfc.json">MDFC-Daten</a></p>
<h2>MDFCs im früheren B3-Randomswap</h2><table><thead><tr><th>Karte</th><th>Drawn</th><th>Played</th><th>T4</th></tr></thead><tbody>'''+''.join(mr)+'''</tbody></table>
<p>Played enthält auch die Zauberseite. Sea Gate Restoration und Sink into Stupor haben niedrigere Drawn-Werte als viele Länder. Die Flexibilität und Kartenrollen sind bei einem gezielten Test zu berücksichtigen. Die Werte stammen aus einer anderen Kohorte.</p>
<h2>Nächste Schritte</h2><p>1. Alpha behalten. 2. Falls die getappten Landdrops stören, Seachrome Coast gegen Three Tree City gezielt erneut prüfen. 3. MDFCs nur bei ausreichender Interaktions- und Kartenqualität ersetzen.</p></html>'''
    (a.out/'report.html').write_text(page)
if __name__=='__main__':main()
