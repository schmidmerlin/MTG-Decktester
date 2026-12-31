"""Rebuild the standard Alpha reports from the existing B3/B4 cohorts."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
from .audit import ROOT, HERE
from .alpha_pilot import AlphaPilot
from .strategy import RAMP

sys.path.insert(0,str(ROOT/'tools'))
from render_report_shell import render_run

INTERACTION={"An Offer You Can't Refuse","Arcane Denial","Deflecting Swat","Flame of Anor",
 "Mana Sculpt","Olórin's Searing Light","Path to Exile","Swan Song","Urza's Ruinous Blast",
 "Raise the Palisade","Blasphemous Act","Sink into Stupor","Cyclonic Rift","Farewell",
 "Winds of Abandon","Mana Drain","Fierce Guardianship","Swords to Plowshares"}
NOTES={
"Intuition":("Strong","Sucht drei Karten und liefert eine auf die Hand. Friedhofs- und Rückholpfade machen die Wahl wertvoll. Gegnerwahl und verfügbare Ziele prüfen."),
"Mnemonic Deluge":("Uncertain","Sehr hoher Played-Wert bei kleiner B4-Stichprobe. Neun Mana und ein geeignetes Friedhofsziel sind hohe Hürden. Kopien werden gewirkt, echte Ziele prüfen."),
"Unexpected Windfall":("Strong","Vier Mana für zwei Karten und zwei Treasures nach Abwurf. Sofortiger Anschlusszug und zusätzlicher Mana-Spielraum, sofern eine weitere Karte verfügbar ist."),
"Inspired Ultimatum":("Uncertain","Starker B3-Wert und hoher B4-Played-Wert. Sieben Mana mit drei Farben erschweren den Einsatz. B4-Played selektiert günstige Situationen."),
"Cyclonic Rift":("Strong","Zwei Mana für gezielten Bounce oder sieben für einseitigen Massenbounce. B4 T4 schwach, die flexible Interaktion bleibt wertvoll. Overload-Nutzung gesondert prüfen."),
"Expressive Iteration":("Strong","Zwei Mana für Kartenauswahl und möglichen zweiten Zugriff. Exilkarte im selben Zug spielbar, Landdrop und Timing beachten."),
"World at War":("Uncertain","Fünf Mana und Rebound können mehrere Angriffe ermöglichen. Zusätzlicher Kampf nach der ersten postcombat-Hauptphase, dabei werden frühere Angreifer enttappt. Benötigt ein Board."),
"Approach of the Second Sun":("Uncertain","Guter B4-Drawn-Wert, aber zweiter erfolgreicher Einsatz aus der Hand nötig. Hohe Played-Werte können den späten Einsatz widerspiegeln."),
"Sakashima the Impostor":("Uncertain","Kopiert eine Kreatur und bleibt legendär mit eigenem Namen. Vier Mana und ein gutes Ziel nötig. Kopie eines Wizards kann Gandalf verstärken."),
"Winds of Abandon":("Uncertain","Zwei Mana für Exil, sechs für einseitiges Massenexil. Gegner bekommen Basisländer. Tempoverlust und Pilotentscheidung beobachten."),
"Seachrome Coast":("Strong","Weiss-blau ohne Lebensverlust, früh häufig ungetappt. Ab dem vierten Land getappt. Bester eingehender Land-Drawn-Wert in beiden Brackets."),
"Polluted Delta":("Strong","Findet in Alpha vor allem blaue Quellen und Triome. Kostet ein Leben und benötigt passende Ziele. Fetch-Zugriffe zählen selbst in Drawn und Played mit."),
"Misty Rainforest":("Strong","Hat in Alpha dieselben verfügbaren Island-Ziele wie Polluted Delta. Flexibilität hängt von der verbleibenden Bibliothek ab. Fetch-Zählung beeinflusst den Vergleich."),
"Spirebluff Canal":("Strong","Blau-rot früh ungetappt ohne Lebensverlust. Ab dem vierten Land getappt. Sinnvoll für frühe Wizards und günstige Spells.")
}

def main():
    pilot=AlphaPilot()
    for bracket in ('B3','B4'):
        folder=HERE/'results'/('alpha-random-'+bracket.lower()+'-300')
        config=json.loads((folder/'run.json').read_text())
        summary=json.loads((folder/'summary.json').read_text())
        with (folder/'cards.csv').open() as f: rows=list(csv.DictReader(f))
        for r in rows:
            for k in ('n','wins','wr','lo','hi'): r['tutored_'+k]=''
            n=r['card']; typ=pilot.data.get(n,{}).get('type_line','').split(' // ')[0]
            r['origin']='Commander' if n=='Gandalf, Party Guest' else 'Main' if n in config['deck'] else 'Testboard'
            r['category']=('Commander' if r['origin']=='Commander' else 'Land' if pilot.is_land_option(n) else
               'Mana/Ramp' if n in RAMP or n in {'Sol Ring','Talisman of Conviction','Storm-Kiln Artist'} else
               'Interaction/Protection' if n in INTERACTION else 'Creature' if 'Creature' in typ else 'Utility')
            for m in ('drawn','played','t4'):
                r[m+'_rank']=''
        for m in ('drawn','played','t4'):
            eligible=sorted((r for r in rows if int(r[m+'_n'])>=20 and not
                (r['origin']=='Commander' and m in ('drawn','t4'))),
                key=lambda r: int(r[m+'_wins'])/int(r[m+'_n']),reverse=True)
            last=None
            for i,r in enumerate(eligible,1):
                value=int(r[m+'_wins'])/int(r[m+'_n'])
                if value!=last: rank,last=i,value
                r[m+'_rank']=rank
        for r in rows:
            ranks=[r[m+'_rank'] for m in ('drawn','played','t4')]
            r['rank_sum']=sum(map(int,ranks)) if all(ranks) else ''
        rows.sort(key=lambda r:(int(r['rank_sum']) if r['rank_sum'] else 999,r['card']))
        with (folder/'cards.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
        # Actual composition and deck WR by starting composition, with MDFCs as lands.
        comp=defaultdict(Counter)
        with gzip.open(folder/'games.jsonl.gz','rt') as f:
            for line in f:
                g=json.loads(line)
                if g['outcome'] not in ('win','loss','draw'):continue
                deck=(set(config['deck'])-set(g['removed']))|set(g['added'])
                vals={'lands':sum(pilot.is_land_option(n) for n in deck),
                    'ramp':sum(n in RAMP for n in deck),
                    'creatures':sum('Creature' in pilot.data[n]['type_line'].split() for n in deck)}
                for k,v in vals.items():comp[k,v].update(n=1,w=int(g['outcome']=='win'))
        with (folder/'composition.csv').open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['bracket','metric','count','n','wr'])
            for (k,v),c in sorted(comp.items()):w.writerow([bracket,k,v,c['n'],100*c['w']/c['n']])
        (folder/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
        summary.update(report_title='Gandalf Alpha · '+bracket+' · 2+1 random swaps',
            description=f"Frozen Alpha · 2 nonland and 1 land swap per game · {summary['games']} games, {summary['valid']} valid, WR {summary['overall_wr']}%, {summary['outcomes'].get('limit',0)} limits. 300 incoming Drawn minimum. Tutor access was not collected. Rank minimum N=20.",
            metric_schema='alpha-natural-fetch-tutor-unmeasured-v1', unmeasured_metrics=['tutored'],
            report_correction='Canonical shell, reference origin and category, N>=20 competition ranks, composition by valid outcome. No new games.')
        (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        (folder/'analysis.md').write_text(qualitative())
        variants=Counter()
        with gzip.open(folder/'games.jsonl.gz','rt') as f:
            for line in f:
                g=json.loads(line)
                variants[tuple(sorted(g['added'])),tuple(sorted(g['removed']))]+=1
        with (folder/'analysis.md').open('a') as f:
            f.write(f"\n## {bracket} · Testbudget\n\nGeplant war N=300 Drawn je Eingangskarte. Tatsächlich {summary['games']} Partien, {len(variants)} unterschiedliche Varianten, maximal {max(variants.values())} Partien je Variante. Seed-Start {config['seed']}, Sitz zyklisch. Zwei Nichtländer und ein Land pro Partie. Alle 24 ungeschützten Nichtländer und 39 Landoptionen waren als Cuts zugelassen. Konkrete Ziehungen und Ausschlüsse stehen in run.json und selection.json. Keine zusätzlichen Spiele für diesen Bericht.\n")
        page=render_run(folder,bracket).replace('<p><a href="analysis.md">Interpretation</a>', '<p><a href="analysis.html">Qualitative review</a> · <a href="analysis.md">Interpretation</a>')
        (folder/'report.html').write_text(page)
        (folder/'analysis.html').write_text(qualitative_html())
        from report_validation import validate_report
        validate_report(folder,[r['card'] for r in rows],config['pool']+config['land_pool'],bracket,True)

def qualitative():
    lines=['# Gandalf Alpha · B3 und B4 – qualitative Auswahl','',
      'Auswahl aus den 36 Eingangskarten. Drawn mindestens Median der 25 Nichtländer bzw. 11 Länder in beiden Brackets. Die Tags sind fachliche Vorschläge, keine freigegebenen Deckänderungen.',
      '', '| Karte | B3 Drawn / Played / T4 | B4 Drawn / Played / T4 | Urteil | Begründung |',
      '|---|---|---|---|---|']
    data=[]
    for b in ('b3','b4'):
        p=HERE/'results'/('alpha-random-'+b+'-300')/'cards.csv'
        with p.open() as f:data.append({r['card']:r for r in csv.DictReader(f)})
    for n,(tag,reason) in NOTES.items():
        vals=[]
        for d in data:
            r=d[n];vals.append(' / '.join(f"{float(r[m+'_wr']):.1f}% ({r[m+'_n']})" if r[m+'_wr'] else '–' for m in ('drawn','played','t4')))
        lines.append('| '+ ' | '.join([f'[{n}](https://scryfall.com/search?q=%21%22'+n.replace(' ','+')+'%22)',*vals,tag,reason])+' |')
    lines += ['', '## Grenzen','',
      'Die Mediane sind ein Suchfilter, keine Signifikanzgrenze. Drawn, Played und T4 überlappen. Je Spiel wurden drei Karten getauscht. Die Werte sind bedingt auf Zugriff und erlauben keine isolierte Wirkungsschätzung. Fetch-Ziele zählen als Drawn und Played. Tutor Draw wurde nicht separat gespeichert.',
      '', '## Nächste Schritte','',
      '1. Bevorzugt Sequential Swaps mit Intuition, Unexpected Windfall, Cyclonic Rift und Seachrome Coast gegen passende ungeschützte Alpha-Slots prüfen. B3 und B4 getrennt, mit gepaarten Seeds und unveränderter Referenz. Erst eine nachgewiesene Verbesserung begründet einen Vorschlag.',
      '2. Falls die späten Karten entscheidend sind, Mnemonic Deluge und Inspired Ultimatum einzeln prüfen. Kosten und tatsächlich nutzbare Ziele sind offene Fragen.',
      '3. Für Cyclonic Rift Overload-Häufigkeit und Einsatzzeit protokollieren. Dafür ist eine gezielte Diagnose sinnvoll, bevor B4 aus der WR allein beurteilt wird.',
      '', 'Keine neuen Partien und keine Änderungen an Alpha.']
    return '\n'.join(lines)+'\n'

def qualitative_html():
    from html import escape
    ds=[]
    for b in ('b3','b4'):
        p=HERE/'results'/('alpha-random-'+b+'-300')/'cards.csv'
        with p.open() as f: ds.append({r['card']:r for r in csv.DictReader(f)})
    rows=[]
    for n,(tag,reason) in NOTES.items():
        cells=[f'<a href="https://scryfall.com/search?q=%21%22{escape(n).replace(" ","+")}%22">{escape(n)}</a>']
        for d in ds:
            r=d[n]
            cells.extend(f"{float(r[m+'_wr']):.1f}% (N={r[m+'_n']})" if r[m+'_wr'] else '—' for m in ('drawn','played','t4'))
        cells.extend([tag,escape(reason)])
        rows.append('<tr>'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>')
    return ('<!doctype html><html lang="de"><meta charset="utf-8"><title>Gandalf · qualitative review</title>'
      '<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:16px system-ui;margin:24px;color:#17202a}table{border-collapse:collapse}td,th{padding:8px;border:1px solid #bbb}th{background:#263849;color:white}p{max-width:1000px}</style>'
      '<h1>Gandalf Alpha · qualitative Auswahl</h1><p>Drawn mindestens Median der eingehenden Nichtländer bzw. Länder in beiden Brackets. Tags sind Vorschläge. Keine isolierte Wirkungsschätzung.</p>'
      '<p><a href="https://schmidmerlin.github.io/MTG-Decktester/reports/gandalf/alpha-random-b3-300/report.html">B3</a> · <a href="https://schmidmerlin.github.io/MTG-Decktester/reports/gandalf/alpha-random-b4-300/report.html">B4</a> · <a href="analysis.md">Textbericht</a></p>'
      +'<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in ('Karte','B3 Drawn','B3 Played','B3 T4','B4 Drawn','B4 Played','B4 T4','Urteil','Begründung'))+
      '</tr></thead><tbody>'+''.join(rows)+'</tbody></table><p>Je Partie drei gleichzeitige Swaps. Played und T4 sind bedingt auf den Zugriff. Tutorzugriffe wurden nicht separat erfasst.</p></html>')

if __name__=='__main__':main()
