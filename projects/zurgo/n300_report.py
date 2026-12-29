"""Render the first N300 sample. Access includes opening hands and other access."""
import csv
import html
import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / 'n300'

def main():
    data = json.loads((OUT / 'results.json').read_text())
    with (HERE / 'full_card_review.csv').open() as f:
        packages = {r['card']: r['component'] for r in csv.DictReader(f)}
    rows = []
    for name, package in packages.items():
        row = [name, package]
        for bracket in ('B3', 'B4'):
            c = data['brackets'][bracket]['cards'][name]
            for count, wins in (('drawn','drawn_wins'), ('played','played_wins'), ('t4_access','t4_wins')):
                n = c.get(count, 0)
                row.extend([n, round(100*c.get(wins,0)/n, 1) if n else None])
        rows.append(row)
    header = ['Karte','Paket'] + [f'{b} {m}' for b in ('B3','B4') for m in
             ('Zugriff N','WR Zugriff %','Gespielt N','WR gespielt %','Zugriff bis R4 N','WR bis R4 %')]
    with (OUT / 'cards.csv').open('w', newline='', encoding='utf8') as f:
        w=csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
    palette = ['#dbeafe','#dcfce7','#fef3c7','#fce7f3','#ede9fe','#e0f2fe']
    colors = {p:palette[i%len(palette)] for i,p in enumerate(sorted(set(packages.values())))}
    esc=lambda x:html.escape(str(x)) if x is not None else '–'
    body = ''.join('<tr style="background:'+colors[r[1]]+'">'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in rows)
    (OUT/'cards.html').write_text('''<!doctype html><meta charset="utf-8"><title>Zurgo N300</title>
<style>body{font:14px system-ui;margin:24px}table{border-collapse:collapse}td,th{padding:6px;border:1px solid #ccc}th{position:sticky;top:0;background:white;cursor:pointer}</style>
<h1>Zurgo N300</h1><p>Alle Karten. Nur abgeschlossene Partien. Zugriff umfasst auch die Starthand. WR bezeichnet die Siegquote der jeweiligen Teilmenge. R4 bezeichnet die Spielrunde.</p><table><thead><tr>'''
       + ''.join('<th onclick="sortTable('+str(i)+')">'+esc(h)+'</th>' for i,h in enumerate(header))
       + '</tr></thead><tbody>'+body+'''</tbody></table><script>
let direction=1;function sortTable(i){let b=document.querySelector('tbody');let r=Array.from(b.rows);direction*=-1;r.sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;return direction*(x!=='–'&&y!=='–'&&x.trim()!==''&&y.trim()!==''&&!isNaN(x)&&!isNaN(y)?Number(x)-Number(y):x.localeCompare(y))});r.forEach(x=>b.appendChild(x))}
</script>''', encoding='utf8')

if __name__ == '__main__':
    main()
