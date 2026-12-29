"""Audit and enrich the completed Zurgo B3 presence report."""
import argparse
from collections import Counter, defaultdict
import csv
import html
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.card_inspect import attach
from tools.report_validation import validate_report


def colour_rows(page, rows):
    palette = {
        'Länder': ('#e5e7eb','#b8c0cc'), 'Mana/Ramp': ('#d5ead6','#93c59a'),
        'Interaction/Protection': ('#e7ddf3','#ba9fd5'),
        'Creature': ('#fff1d6','#e7c280'), 'Kreaturen': ('#fff1d6','#e7c280'),
        'Commander': ('#ffe3ac','#e5ba63')}
    it = iter(rows)
    def replace(match):
        r = next(it)
        colours = palette.get(r['category'], ('#dce9f4','#9bbfdf'))
        return '<tr style="background:'+colours[r['origin']=='Sideboard']+'">'
    return re.sub(r'<tr style="background:#[0-9a-fA-F]+">', replace, page)


def finalize(source, report):
    source, report = Path(source), Path(report)
    summary = json.loads((source/'summary.json').read_text())
    variants = {v['id']: v for v in map(json.loads, (source/'variants.jsonl').open())}
    with (report/'cards.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    names = sorted(summary['stats'])
    index = {n:i for i,n in enumerate(names)}
    commander = {n for n in names if summary['stats'][n]['in']['n'] == sum(
        summary['outcomes'].get(k, 0) for k in ('win','loss','draw'))} - set(summary['main'])
    stats = {n: {m:Counter() for m in ('in','out','drawn','played','t4','tutored')} for n in names}
    seen = set()
    fields = ['variant','seed','seat','outcome','round','reason','drawn_mask','played_mask','t4_mask','tutored_mask']
    with (report/'games.csv').open('w', encoding='utf8', newline='') as out:
        w = csv.DictWriter(out, fieldnames=fields)
        w.writeheader()
        for line in (source/'games.jsonl').open(encoding='utf8'):
            g = json.loads(line)
            assert g['seed'] not in seen
            seen.add(g['seed'])
            r = {k:g.get(k,'') for k in fields[:6]}
            if g['outcome'] in ('win','loss','draw'):
                present = set(variants[g['variant']]['maindeck']) | commander
                win = g['outcome'] == 'win'
                for n in names:
                    c = stats[n]['in' if n in present else 'out']
                    c['n'] += 1
                    c['wins'] += win
                for m in ('drawn','played','t4','tutored'):
                    mask = 0
                    for n in g[m]:
                        if n not in index:
                            continue
                        mask |= 1 << index[n]
                        stats[n][m]['n'] += 1
                        stats[n][m]['wins'] += win
                    r[m+'_mask'] = format(mask, 'x')
            w.writerow(r)
    for n in names:
        for m, counts in stats[n].items():
            expected = summary['stats'][n][m]
            assert all(counts[k] == expected.get(k,0) for k in ('n','wins')), (n,m,counts,expected)
    (report/'evidence_cards.json').write_text(json.dumps(names,ensure_ascii=False,indent=2)+'\n')
    def num(v):
        return float(v) if v not in ('', None) else None
    cards = {}
    for r in rows:
        metrics = {m.title(): {k:num(r[m+'_'+k]) for k in ('n','wins','wr','lo','hi')}
                   for m in ('overall','drawn','played','t4','tutored')}
        extra = r['origin'] + ' · ' + r['category']
        if r['delta']:
            extra += f" · Δ {float(r['delta']):+.2f} pp ({float(r['delta_lo']):+.2f} bis {float(r['delta_hi']):+.2f})"
        cards[r['card']] = {'brackets': {'B3': {'metrics':metrics,
            'rank_sum':num(r['rank_sum']), 'ranks':{m:num(r[m+'_rank']) for m in ('drawn','played','t4')},
            'extra':extra}}}
    page = colour_rows((report/'report.html').read_text(), rows)
    page = re.sub(r'<a href="https://scryfall.com/search\?[^"]*">(.*?)</a>',
        lambda m: '<button class="inspect-link" data-card="'+m.group(1).replace('"','&quot;')+'">'+m.group(1)+'</button>', page)
    # Replace existing file links for the audit evidence.
    base = 'https://github.com/schmidmerlin/MTG-Decktester/blob/main/projects/zurgo/results/2026-12-29-b3-presence/'
    page = page.replace('<input id="filter"', '<p><a href="'+base+'games.csv">Partiennachweis</a> · <a href="'+base+'evidence_cards.json">Bitreihenfolge</a></p><input id="filter"')
    page = page.replace('</html>', '''<script>document.addEventListener('click',e=>{let b=e.target.closest('[data-card]');if(b)window.cardInspect.open(b.dataset.card)})</script></html>''')
    page = attach(page, cards)
    (report/'report.html').write_text(page, encoding='utf8')
    result = validate_report(report, names, bracket='B3')
    print('Audit passed', len(seen), result)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('report')
    a=p.parse_args()
    finalize(a.source,a.report)
