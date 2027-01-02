"""Compare fixed Sarkhan deck cohorts without pooling their card statistics."""
import argparse
import csv
import html
import json
from pathlib import Path

from .audit import HERE

OLD = HERE/'results/b3-goldspan-n500-20270102/report'
NEW = HERE/'results/b3-final-n1000-20270102/report'
METRICS = ('drawn', 'played', 't4', 'tutored')


def read_cards(folder):
    with (folder/'cards.csv').open(newline='') as f:
        return {r['card']: r for r in csv.DictReader(f)}


def compare(old, new):
    rows = []
    for name in sorted(old.keys() | new.keys()):
        status = 'Beibehalten' if name in old and name in new else 'Entfernt' if name in old else 'Hinzugefügt'
        row = dict(card=name, status=status)
        for label, data in (('alt', old), ('neu', new)):
            row[label+'_copies'] = int(data[name]['copies']) if name in data else 0
            for m in METRICS:
                for field in ('n', 'wins', 'wr', 'lo', 'hi'):
                    value = data.get(name, {}).get(m+'_'+field, '')
                    row[f'{label}_{m}_{field}'] = float(value) if value != '' else None
        for m in METRICS:
            a, b = row[f'alt_{m}_wr'], row[f'neu_{m}_wr']
            row[m+'_delta_pp'] = b-a if a is not None and b is not None else None
        rows.append(row)
    return rows


def build(dest):
    dest.mkdir(parents=True, exist_ok=True)
    rows = compare(read_cards(OLD), read_cards(NEW))
    with (dest/'comparison.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    old_summary = json.loads((OLD/'summary.json').read_text())
    new_summary = json.loads((NEW/'summary.json').read_text())
    summary = dict(original=dict(cohort=OLD.parent.name, **old_summary),
                   final=dict(cohort=NEW.parent.name, **new_summary),
                   counts={s:sum(r['status']==s for r in rows)
                           for s in ('Beibehalten','Entfernt','Hinzugefügt')},
                   note='Separate fixed-deck cohorts. Differences are descriptive and unpaired.')
    (dest/'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False)+'\n')
    lines = ['# Sarkhan – ursprüngliche und finale Liste', '',
             'Referenz ist die ursprüngliche Liste im Goldspan-N500-Lauf vor den Swaps. '
             'Die Kartenmenge entspricht der korrigierten N300-Liste. Die finale Liste wurde mit N1000 auf frischen Seeds getestet.',
             '', f"Deck-WR {old_summary['win_rate']:.1f} % ({old_summary['valid']} gültig) "
             f"gegenüber {new_summary['win_rate']:.1f} % ({new_summary['valid']} gültig).",
             '', '## Kartenwechsel', '', 'Die folgenden Listen zeigen Mengenunterschiede, keine kausal bestätigten Einzel-Swaps.']
    for status, label, cohort in [('Entfernt', 'Entfernt', 'alt'), ('Hinzugefügt', 'Hinzugefügt', 'neu')]:
        lines += ['', '### '+label, '', '| Karte | Drawn WR | N |', '|---|---:|---:|']
        subset = sorted((r for r in rows if r['status']==status),
                        key=lambda r: -(r[f'{cohort}_drawn_wr'] or 0))
        for r in subset:
            wr, n = r[f'{cohort}_drawn_wr'], r[f'{cohort}_drawn_n']
            lines.append(f"| {r['card']} | {wr:.1f} % | {int(n)} |" if wr is not None
                         else f"| {r['card']} | – | – |")
    lines += ['', '## Grösste Veränderungen bei beibehaltenen Karten', '',
              '| Karte | Alt | Neu | Δ |', '|---|---:|---:|---:|']
    shared = [r for r in rows if r['drawn_delta_pp'] is not None]
    shared.sort(key=lambda r:r['drawn_delta_pp'])
    for r in shared[:5]+shared[-5:][::-1]:
        lines.append(f"| {r['card']} | {r['alt_drawn_wr']:.1f} % ({int(r['alt_drawn_n'])}) | "
                     f"{r['neu_drawn_wr']:.1f} % ({int(r['neu_drawn_n'])}) | {r['drawn_delta_pp']:+.1f} pp |")
    lines += ['', '## Interpretation',
              'Drawn, Played und T4 sind bedingte Siegquoten. Unterschiede berücksichtigen die veränderte Deck-WR, '
              'gleichzeitige Kartenwechsel und Stichprobenunsicherheit nur beschreibend. '
              'Die Läufe haben unterschiedliche Seeds und Stichproben. Die Cascade-Korrektur wurde nach einem '
              'technischen Fehler im finalen Lauf vorgenommen. Ein isolierter Effekt einzelner Karten ist nicht ableitbar.',
              '', 'Die Tabelle enthält alle Karten beider Listen. Leere Werte bedeuten, dass die Karte in der betreffenden '
              'Liste fehlte oder für diese Kennzahl nicht beobachtet wurde. Tutor Draw bleibt separat.']
    (dest/'analysis.md').write_text('\n'.join(lines)+'\n')
    def esc(v):
        return html.escape(str(v), quote=True)
    def cell(v):
        return '<td>'+esc(v)+'</td>'
    def stat(r, label, metric):
        n, wr = r[f'{label}_{metric}_n'], r[f'{label}_{metric}_wr']
        if wr is None:
            return '<td data-v="">–</td>'
        lo, hi = r[f'{label}_{metric}_lo'], r[f'{label}_{metric}_hi']
        return f'<td data-v="{wr}">{wr:.1f}% ({int(n)})<small>95% {lo:.1f}–{hi:.1f}%</small></td>'
    def delta(r, metric):
        v = r[metric+'_delta_pp']
        return '<td data-v="">–</td>' if v is None else f'<td data-v="{v}">{v:+.1f} pp</td>'
    rows.sort(key=lambda r:(r['drawn_delta_pp'] is None, -(r['drawn_delta_pp'] or 0), r['card']))
    body = []
    for r in rows:
        cells = cell(r['card'])+cell(r['status'])
        for m in METRICS:
            cells += stat(r,'alt',m)+stat(r,'neu',m)+delta(r,m)
        body.append('<tr>'+cells+'</tr>')
    headers = ['Karte','Status'] + [f'{m} {v}' for m in ('Drawn','Played','T4','Tutor Draw') for v in ('alt','neu','Δ')]
    page = '''<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Sarkhan Listenvergleich</title>
<style>html{text-size-adjust:none;-webkit-text-size-adjust:none}body{font:15px system-ui;color:#17202a;margin:2rem}
table{border-collapse:collapse}th,td{padding:.5rem;border-bottom:1px solid #ccc;white-space:nowrap;text-align:left}
th{cursor:pointer;position:sticky;top:0;background:#eee}small{display:block;color:#555}</style></head><body>
<h1>Sarkhan B3 – ursprüngliche und finale Liste</h1>'''
    page += f"<p>Original N500 · {old_summary['valid']} gültig · {old_summary['win_rate']:.1f}% WR. "
    page += f"Final N1000 · {new_summary['valid']} gültig · {new_summary['win_rate']:.1f}% WR.</p>"
    page += '<p>Drawn-WR ist die primäre Kennzahl. Δ in Prozentpunkten. Die Kohorten sind ungepaart; '
    page += 'gleichzeitige Deckänderungen und Stichproben beeinflussen die Werte.</p>'
    page += '<p><a href="comparison.csv">Alle Werte als CSV</a> · <a href="summary.json">Laufdaten</a> · <a href="analysis.md">Kartenwechsel</a></p>'
    page += '<label>Suche <input id="q"></label> <label>Status <select id="status"><option>Alle</option><option>Beibehalten</option><option>Hinzugefügt</option><option>Entfernt</option></select></label>'
    page += '<table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    page += '''<script>
const body=document.querySelector('tbody'),q=document.querySelector('#q'),s=document.querySelector('#status');
function filter(){for(const r of body.rows)r.hidden=!(r.cells[0].textContent.toLowerCase().includes(q.value.toLowerCase())&&(s.value==='Alle'||r.cells[1].textContent===s.value))}
q.oninput=filter;s.onchange=filter;
document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let d=h.dataset.d==='1'?-1:1;h.dataset.d=d;
[...body.rows].sort((a,b)=>{let x=a.cells[i],y=b.cells[i],u=x.dataset.v,v=y.dataset.v;
if(u!==undefined&&v!==undefined){if(u==='')return v===''?0:1;if(v==='')return -1;return d*(Number(u)-Number(v))}
return d*x.textContent.localeCompare(y.textContent)}).forEach(r=>body.append(r))});
</script></body></html>'''
    (dest/'report.html').write_text(page)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    build(p.parse_args().out)
