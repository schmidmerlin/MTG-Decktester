"""Build the B3 presence report from a completed, single-cohort run."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import html
import json
import math
from pathlib import Path
from urllib.parse import quote

from .run_b3_presence import is_land
from .review_adapter import submitted
from .sideboard_preflight import load_pool

VALID = {'win', 'loss', 'draw'}
METRICS = ('overall', 'drawn', 'played', 't4', 'tutored')


def wilson(n, wins):
    if not n:
        return ('', '', '')
    z = 1.959963984540054
    p = wins / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (100*p, max(0, 100*(c-h)), min(100, 100*(c+h)))


def metric(row, key, n, wins):
    row[key+'_n'], row[key+'_wins'] = n, wins
    for suffix, value in zip(('wr', 'lo', 'hi'), wilson(n, wins)):
        row[key+'_'+suffix] = value


def write_csv(path, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def category(name, data, origin):
    if origin == 'Commander':
        return 'Commander'
    if is_land(name, data):
        return 'Länder'
    old = CATEGORIES.get(name)
    if old:
        return old
    typ = data[name]['type_line'].split(' // ')[0]
    if name in RAMP:
        return 'Mana/Ramp'
    if any(x in name for x in ('Truce', 'Fortitude', 'Boots', 'Pyroblast', 'Elemental Blast', 'Redirect Lightning', 'Abrade', 'Vindicate', 'Vandalblast', 'Opposition Agent')):
        return 'Interaction/Protection'
    if 'Creature' in typ:
        return 'Kreaturen'
    if any(x in name for x in ('Tutor', 'Gamble', 'Jeska', 'Ring', 'Citadel')):
        return 'Draw/Tutor'
    return 'Utility/Finisher'


CATEGORIES = {}
RAMP = {'Ancient Tomb', 'Chrome Mox', 'Mox Amber', 'Mox Diamond', 'Mox Opal',
        'Dark Ritual', "Jeska's Will", 'Simian Spirit Guide', "Bolas's Citadel"}


def build(src, dest):
    global CATEGORIES
    src, dest = Path(src), Path(dest)
    summary = json.loads((src/'summary.json').read_text())
    manifest = json.loads((src/'run.json').read_text())
    if not summary['target_reached']:
        raise ValueError('Presence target not reached')
    dest.mkdir(parents=True, exist_ok=False)
    zones, board, _, extra = load_pool()
    data, _ = submitted()
    data.update(extra)
    old = Path(__file__).parent/'results/n300-retest-b3/cards.csv'
    if old.exists():
        with old.open(encoding='utf8', newline='') as f:
            CATEGORIES = {r['card']: r['category'] for r in csv.DictReader(f)}
    variants = [json.loads(l) for l in (src/'variants.jsonl').open(encoding='utf8')]
    vmap = {v['id']: v for v in variants}
    counts = defaultdict(Counter)
    outcomes = Counter()
    groups = defaultdict(Counter)
    for line in (src/'games.jsonl').open(encoding='utf8'):
        g = json.loads(line)
        outcomes[g['outcome']] += 1
        if g['outcome'] in VALID:
            c = counts[g['variant']]
            c['n'] += 1
            c['wins'] += g['outcome'] == 'win'
    total_n = sum(c['n'] for c in counts.values())
    total_w = sum(c['wins'] for c in counts.values())
    main = zones['Maindeck']
    commanders = zones['Commander']
    pool = list(dict.fromkeys(main + board + commanders))
    treatment = set(summary['eligible'])
    rows = []
    for name in pool:
        origin = 'Commander' if name in commanders else 'Main' if name in main else 'Sideboard'
        s = summary['stats'][name]
        ni, wi = s['in']['n'], s['in']['wins']
        no, wo = s['out'].get('n', 0), s['out'].get('wins', 0)
        row = dict(bracket='B3', card=name, origin=origin, category=category(name, data, origin))
        metric(row, 'overall', ni, wi)
        for key in METRICS[1:]:
            metric(row, key, s[key].get('n', 0), s[key].get('wins', 0))
        row.update(in_n=ni, in_wins=wi, out_n=no, out_wins=wo,
                   in_wr=100*wi/ni if ni else '', out_wr=100*wo/no if no else '',
                   delta='', delta_lo='', delta_hi='', delta_se='')
        if name in treatment and ni and no:
            pi, po = wi/ni, wo/no
            scores = []
            for vid, c in counts.items():
                inside = name in vmap[vid]['maindeck']
                a, b = (c['n'], c['wins']) if inside else (0, 0)
                d, e = (0, 0) if inside else (c['n'], c['wins'])
                scores.append((b-pi*a)/ni - (e-po*d)/no)
            se = math.sqrt(len(scores)/(len(scores)-1)*sum(x*x for x in scores)) if len(scores)>1 else 0
            delta = 100*(pi-po)
            row.update(delta=delta, delta_lo=delta-1.96*100*se,
                       delta_hi=delta+1.96*100*se, delta_se=100*se)
        rows.append(row)
    for key in ('drawn', 'played', 't4'):
        eligible = sorted((r for r in rows if r[key+'_n'] >= 20),
                          key=lambda r: -r[key+'_wr'])
        last, rank, ranks = None, 0, {}
        for i, r in enumerate(eligible, 1):
            val = r[key+'_wr']
            if val != last:
                rank = i
            ranks[r['card']] = rank
            last = val
        for r in rows:
            r[key+'_rank'] = ranks.get(r['card'], '')
    for r in rows:
        ranks = [r[k+'_rank'] for k in ('drawn', 'played', 't4')]
        r['rank_sum'] = sum(ranks) if all(ranks) else ''
    rows.sort(key=lambda r: (r['rank_sum'] == '', r['rank_sum'] or 0, r['card']))
    composition = []
    for v in variants:
        c = counts[v['id']]
        lands = sum(is_land(n, data) for n in v['maindeck'])
        ramps = sum(n in RAMP or n in CATEGORIES and CATEGORIES[n] in ('Mana/Ramp', 'Ramp') for n in v['maindeck'])
        creatures = sum('Creature' in data[n]['type_line'].split(' // ')[0] for n in v['maindeck'])
        composition.append(dict(variant=v['id'], deck_sha256=v['sha256'], lands=lands,
                                ramp=ramps, creatures=creatures, n=c['n'], wins=c['wins'],
                                wr=100*c['wins']/c['n'] if c['n'] else ''))
    report_summary = dict(bracket='B3', outcomes=dict(outcomes),
        technical_limits={k:v for k,v in outcomes.items() if k not in VALID},
        valid_games=total_n, wins=total_w, deck_wr=100*total_w/total_n,
        variants=len(variants), eligible=len(treatment), cards=len(rows),
        target_per_state=manifest['target_per_presence_state'],
        minimum_in=min(summary['stats'][n]['in']['n'] for n in treatment),
        minimum_out=min(summary['stats'][n]['out']['n'] for n in treatment),
        target_reached=True, selection='Adaptive weighted random, six nonland swaps',
        uncertainty='Approximate 95% variant-cluster sandwich intervals for delta; Wilson for conditional WR',
        limitations=manifest['limitations'] + ['Multi-swap associations are not isolated card effects.',
                    'Technical and turn limits excluded; possible selection bias.',
                    'Adaptive selection and shared game outcomes limit interval interpretation.'])
    write_csv(dest/'cards.csv', rows)
    write_csv(dest/'composition.csv', composition)
    write_csv(dest/'sources.csv', [dict(path=p, sha256=h) for p,h in manifest['sources'].items()])
    (dest/'selection.json').write_text(json.dumps(variants, ensure_ascii=False, indent=2)+'\n')
    (dest/'summary.json').write_text(json.dumps(report_summary, ensure_ascii=False, indent=2)+'\n')
    (dest/'run.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    cols = [('card','Karte'),('origin','Pool'),('category','Kategorie'),('in_n','Drin N'),
            ('in_wr','Drin WR'),('out_n','Draussen N'),('out_wr','Draussen WR'),
            ('delta','Δ WR pp'),('delta_lo','Δ 95% unten'),('delta_hi','Δ 95% oben'),
            ('drawn_n','Drawn N'),('drawn_wr','Drawn WR'),('played_n','Played N'),
            ('played_wr','Played WR'),('t4_n','T4 N'),('t4_wr','T4 WR'),
            ('rank_sum','Rank sum'),('tutored_n','Tutor N'),('tutored_wr','Tutor WR')]
    def cell(r,k):
        value = r[k]
        if k == 'card':
            url = 'https://scryfall.com/search?q='+quote('!"'+r[k]+'"')
            return '<a href="'+html.escape(url, quote=True)+'">'+html.escape(r[k])+'</a>'
        if value == '':
            return '–'
        if isinstance(value, float):
            return f'{value:.2f}'
        return html.escape(str(value))
    headers = ''.join('<th><button onclick="sortCol('+str(i)+')">'+html.escape(label)+'</button></th>' for i,(_,label) in enumerate(cols))
    body = ''
    for r in rows:
        color = {'Länder':'#e5e7eb','Mana/Ramp':'#d5ead6','Kreaturen':'#fff1d6',
                 'Interaction/Protection':'#e7ddf3','Draw/Tutor':'#dbeafe',
                 'Commander':'#f8d6d6'}.get(r['category'],'#f2e5d6')
        body += '<tr style="background:'+color+'">'+''.join('<td>'+cell(r,k)+'</td>' for k,_ in cols)+'</tr>'
    page = '''<!doctype html><html lang="de"><meta charset="utf-8"><title>Zurgo B3 Randomswap</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:15px system-ui;margin:2rem;color:#20252a}table{border-collapse:collapse}td,th{padding:.42rem .6rem;border-bottom:1px solid #ccc;white-space:nowrap;text-align:right}td:first-child,th:first-child{text-align:left}th{background:#e5e7eb;position:sticky;top:0}button{cursor:pointer;border:0;background:transparent;font-weight:bold}input{padding:.5rem}</style>
<h1>Zurgo B3 Randomswap</h1><p>STATS</p>
<p>Δ = WR mit Karte minus WR ohne Karte in den Decklisten, in Prozentpunkten. Die drei Standardwerte beziehen sich auf Spiele mit natürlichem Ziehen, Ausspielen bzw. Ziehen bis zum Ende des eigenen vierten Zuges. Leere Werte sind nicht messbar.</p>
<p>Die sechs gleichzeitigen Tausche erlauben keine isolierte Wirkungsschätzung. Die Δ-Intervalle sind näherungsweise nach Varianten geclustert. Technische und Rundenlimits sind ausgeschlossen. Abstrakte Gegner begrenzen die Aussagekraft.</p>
<p><a href="cards.csv">Karten CSV</a> · <a href="summary.json">Zusammenfassung</a> · <a href="selection.json">Varianten</a> · <a href="composition.csv">Deckstruktur</a> · <a href="run.json">Laufdaten</a> · <a href="sources.csv">Quellhashes</a></p>
<input id="filter" placeholder="Karte suchen" oninput="filterRows()">
<table><thead><tr>HEADERS</tr></thead><tbody>BODY</tbody></table>
<script>let last=-1,dir=1;function sortCol(i){dir=last===i?-dir:1;last=i;let t=document.querySelector('tbody');[...t.rows].sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent;if(x==='–')return y==='–'?0:1;if(y==='–')return -1;return dir*(i<3?x.localeCompare(y):Number(x)-Number(y))}).forEach(r=>t.appendChild(r))}function filterRows(){let q=document.getElementById('filter').value.toLowerCase();for(let r of document.querySelector('tbody').rows)r.hidden=!r.textContent.toLowerCase().includes(q)}</script></html>'''
    text = (f"{total_n} gültige Partien, {total_w} Siege ({100*total_w/total_n:.2f} %), "
            f"{len(variants)} Varianten. Mindestens {report_summary['minimum_in']} drin und "
            f"{report_summary['minimum_out']} draussen je tauschbarer Karte. "
            f"Ausgeschlossen {sum(report_summary['technical_limits'].values())}.")
    (dest/'report.html').write_text(page.replace('STATS',html.escape(text)).replace('HEADERS',headers).replace('BODY',body), encoding='utf8')
    return report_summary


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('destination')
    a = p.parse_args()
    print(json.dumps(build(a.source, a.destination), ensure_ascii=False, indent=2))
