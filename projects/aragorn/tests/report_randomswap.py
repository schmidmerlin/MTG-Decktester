"""Summarise a single randomswap cohort without pooling incompatible runs."""
import argparse, csv, html, json, math, sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'baseline_v06/engine'))
sys.path.insert(0,str(ROOT/'tools'))
import testboard_cards
import run_current as common
import common as metadata

def wilson(w,n):
    if not n:return (None,None,None)
    z=1.95996398454;p=w/n;d=1+z*z/n
    c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*p,100*(c-h),100*(c+h)

def category(n):
    if n==common.zones['Commander'][0]:return 'Commander'
    if common.landopt(n):return 'Land'
    if n in common.ACCEL:return 'Mana/Ramp'
    if n in ('Arcane Denial','Fierce Guardianship','Flare of Fortitude','Flawless Maneuver','Erode',
             'Path to Exile','Swan Song','Swords to Plowshares','Boromir, Warden of the Tower',
             'Mother of Runes','March of Otherworldly Light','Get Lost','Generous Gift',
             'Beast Within','Chaos Warp','Resculpt',"Dovin's Veto",'Flusterstorm',
             "An Offer You Can't Refuse","Teferi's Protection",'Heroic Intervention',
             'Veil of Summer',"Tamiyo's Safekeeping",'Boros Charm'):return 'Interaction/Protection'
    if common.iscre(n):return 'Creature'
    return 'Utility'

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('run',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--pool',type=Path)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    sel=json.loads((a.run/'selection.json').read_text())
    board=json.loads((ROOT/'projects/aragorn/testboard.json').read_text())
    if a.pool:
        entries=json.loads(a.pool.read_text())['cards']
        board=[c['name'] for c in entries]
        for c in entries:
            if c.get('metadata'):
                metadata.cards[c['name']]=c['metadata']
    main=common.zones['Maindeck'];cmd=common.zones['Commander'][0]
    names=[cmd,*main,*board]
    assert len(names)==len(set(names))
    decks={-1:set(main)|{cmd}}
    for v in sel:decks[v['id']]=(set(main)-set(v['removed']))|set(v['added'])|{cmd}
    stats={b:{n:defaultdict(Counter) for n in names} for b in ('B3','B4')}
    outcomes=defaultdict(Counter);source=defaultdict(Counter);ordinal=defaultdict(Counter)
    distributions=defaultdict(Counter);limits=defaultdict(Counter)
    # Registered acceleration includes conditional and one-shot mana sources.
    extra_ramp={'Smothering Tithe',"Jeska's Will",'Ragavan, Nimble Pilferer',
                'Elvish Spirit Guide','Ruby, Daring Tracker'}
    sizes={v:dict(Lands=sum(bool(common.landopt(n)) for n in d if n!=cmd),
                  Ramp=sum((n in common.ACCEL or n in extra_ramp) and not common.landopt(n) for n in d if n!=cmd),
                  Creatures=sum(common.iscre(n) for n in d if n!=cmd))
           for v,d in decks.items()}
    import gzip
    plain = a.run / "games.jsonl"
    stream = plain.open(encoding="utf8") if plain.exists() else gzip.open(
        a.run / "games.jsonl.gz", "rt", encoding="utf8")
    for line in stream:
        r=json.loads(line);b=r['bracket'];v=r['variant'];o=r['outcome']
        outcomes[(b,'baseline' if v==-1 else 'swaps')][o]+=1
        if o not in ('win','loss','draw'):
            limits[(b,r.get('route') or o)]['n']+=1
            continue
        win=int(o=='win');deck=decks[v]
        if 'cards' in r:
            # Compact archives retain every accessed or played card.
            r['records']={n:dict(played=None) for n in deck}
            r['access']={}
            for n,access,played in r['cards']:
                r['records'][n]['played']=played
                if access is not None:r['access'][n]=access
        for metric,count in sizes[v].items():
            distributions[(b,metric,count)]['n']+=1
            distributions[(b,metric,count)]['w']+=win
        for n in deck:
            s=stats[b][n];s['overall']['n']+=1;s['overall']['w']+=win
            rec=r['records'][n];acc=r['access'].get(n)
            if rec['played'] is not None:
                s['played']['n']+=1;s['played']['w']+=win
            if acc:
                orig=acc['origin']
                if orig in ('opening','normal','extra'):
                    s['drawn']['n']+=1;s['drawn']['w']+=win
                    if acc['turn']<=4:
                        s['t4']['n']+=1;s['t4']['w']+=win
                elif orig=='tutor':
                    s['tutored']['n']+=1;s['tutored']['w']+=win
                key=(b,n,orig,acc.get('source') or '')
                source[key]['n']+=1;source[key]['w']+=win
                if acc.get('ordinal') is not None:
                    ordinal[(b,n,orig)][str(acc['ordinal'])]+=1
    rows=[]
    brackets=sorted({b for b,_ in outcomes})
    for b in brackets:
        ranks={}
        for m in ('drawn','played','t4'):
            eligible=[n for n in names if stats[b][n][m]['n']>=20]
            scores={n:Fraction(stats[b][n][m]['w'],stats[b][n][m]['n']) for n in eligible}
            ranks[m]={n:1+sum(x>scores[n] for x in scores.values()) for n in eligible}
        for n in names:
            row=dict(bracket=b,card=n,origin='Commander' if n==cmd else 'Main' if n in main else 'Testboard',
                     category=category(n))
            for m in ('overall','drawn','played','t4','tutored'):
                z=stats[b][n][m];wr,lo,hi=wilson(z['w'],z['n'])
                row.update({m+'_n':z['n'],m+'_wins':z['w'],m+'_wr':wr,m+'_lo':lo,m+'_hi':hi})
            for m in ('drawn','played','t4'):row[m+'_rank']=ranks[m].get(n)
            rr=[row[m+'_rank'] for m in ('drawn','played','t4')]
            row['rank_sum']=sum(rr) if all(x is not None for x in rr) else None
            row['coverage_target_met']=(row['drawn_n']>=100 and row['t4_n']>=40)
            rows.append(row)
    def writecsv(path,items):
        with path.open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
    writecsv(a.out/'cards.csv',rows)
    sources=[dict(bracket=b,card=n,origin=o,source=s,n=c['n'],wins=c['w'],
                  wr=100*c['w']/c['n']) for (b,n,o,s),c in sorted(source.items())]
    writecsv(a.out/'sources.csv',sources)
    distrows=[dict(bracket=b,metric=m,count=k,n=c['n'],wins=c['w'],
                   wr=100*c['w']/c['n']) for (b,m,k),c in sorted(distributions.items())]
    writecsv(a.out/'composition.csv',distrows)
    summary={'outcomes':{b+' '+group:dict(c) for (b,group),c in sorted(outcomes.items())},
             'variants':len(sel),'technical_limits':[
                 dict(bracket=b,reason=reason,n=c['n']) for (b,reason),c in sorted(limits.items())],
             'composition':distrows,'draw_ordinal_histograms':[
                 dict(bracket=b,card=n,origin=o,counts=dict(c)) for (b,n,o),c in sorted(ordinal.items())],
             'notes':['All valid games including baseline; first access per card.',
                      'Drawn includes opening, normal and extra draws. Tutor access is separate.',
                      'T4 is natural access through own turn 4. Technical limits excluded.',
                      'Multi-card swaps and conditional WRs do not identify individual causal effects.']}
    (a.out/'summary.json').write_text(json.dumps(summary,separators=(',',':'),ensure_ascii=False))
    (a.out/'selection.json').write_text(json.dumps(sel,separators=(',',':'),ensure_ascii=False))
    colors={'Land':('#E5E7EB','#B8C0CC'),'Mana/Ramp':('#D5EAD6','#93C59A'),
            'Interaction/Protection':('#E7DDF3','#BA9FD5'),'Creature':('#FFF1D6','#E7C280'),
            'Utility':('#DCE9F4','#9BBFDF'),'Commander':('#FFE3AC','#E5BA63')}
    headers=['Bracket','Card','Origin','Category','In-deck N','In-deck WR','Drawn N','Drawn WR',
             'Played N','Played WR','T4 N','T4 WR','Rank sum','Tutor N','Tutor WR','Coverage']
    def esc(s):return html.escape(str(s))
    def pct(x):return '' if x is None else f'{x:.1f}%'
    body=[]
    for r in rows:
        col=colors[r['category']][int(r['origin']=='Testboard')]
        vals=[r['bracket'],r['card'],r['origin'],r['category'],r['overall_n'],pct(r['overall_wr']),
              r['drawn_n'],pct(r['drawn_wr']),r['played_n'],pct(r['played_wr']),r['t4_n'],
              pct(r['t4_wr']),r['rank_sum'],r['tutored_n'],pct(r['tutored_wr']),'Met' if r['coverage_target_met'] else 'Low N']
        body.append('<tr style="background:'+col+'"><td>'+esc(vals[0])+'</td><td><button class="inspect-link" data-card="'+html.escape(r['card'],quote=True)+'">'+esc(r['card'])+'</button></td>'+''.join('<td>'+esc(v if v is not None else '')+'</td>' for v in vals[2:])+'</tr>')
    totals=' '.join(f'{b} {g}: {dict(c)}.' for (b,g),c in sorted(outcomes.items()))
    head=''.join('<th tabindex="0">'+esc(x)+'</th>' for x in headers)
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn random swaps</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:15px system-ui;margin:24px;color:#17202a;width:max-content;min-width:900px}table{border-collapse:collapse}td,th{padding:6px 10px;border:1px solid #bbb;white-space:nowrap}th{cursor:pointer;background:#263849;color:white;position:sticky;top:0}input,select{font:inherit;padding:6px}p{max-width:1050px}</style>
<h1>Aragorn · Exploratory swaps</h1><p>'''+esc(totals)+'''</p>
<p>Multiple cards swapped per variant according to the recorded selection. All valid games including the reference are pooled within each bracket. Drawn includes opening and extra draws. T4 is natural access by turn 4. Tutor access is separate. Played is conditional on playing the card. Rank sum requires N ≥ 20 for each metric. Coverage requires Drawn N ≥ 100 and T4 N ≥ 40. Conditional rates are descriptive. Multiple simultaneous swaps cannot isolate individual effects.</p>
<p><a href="cards.csv">Full CSV</a> · <a href="sources.csv">Access sources</a> · <a href="summary.json">Summary and draw ordinals</a> · <a href="selection.json">Variants</a> · <a href="composition.csv">Composition</a></p>
<label>Search <input id="q"></label> <label>Bracket <select id="b"><option>All</option><option>B3</option><option>B4</option></select></label>
<table><thead><tr>'''+head+'''</tr></thead><tbody>'''+''.join(body)+'''</tbody></table>
<script>const t=document.querySelector('tbody'),q=document.querySelector('#q'),b=document.querySelector('#b');function filter(){for(const r of t.rows)r.hidden=!(r.innerText.toLowerCase().includes(q.value.toLowerCase())&&(b.value==='All'||r.cells[0].innerText===b.value))}q.oninput=filter;b.onchange=filter;let last=-1,asc=true;document.querySelectorAll('table:first-of-type th').forEach((h,i)=>{function sort(){asc=last===i?!asc:true;last=i;const a=[...t.rows];a.sort((r,s)=>{let x=r.cells[i].innerText,y=s.cells[i].innerText;if(!x||!y)return x?-1:y?1:0;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return (Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))*(asc?1:-1)});a.forEach(r=>t.appendChild(r))}h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}});</script></html>'''
    distbody=''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in
                   [r['bracket'],r['metric'],r['count'],r['n'],pct(r['wr'])])+'</tr>'
                   for r in distrows)
    section='<h2>Deck composition</h2><p>Counts in the 99-card maindeck. Associations are descriptive.</p><table><thead><tr><th>Bracket</th><th>Metric</th><th>Count</th><th>N</th><th>WR</th></tr></thead><tbody>'+distbody+'</tbody></table>'
    page=page.replace('</script></html>','</script>'+section+'</html>')
    from card_inspect import attach
    from single_bracket_view import inspect_data
    inspect = {}
    for b in brackets:
        part = inspect_data([r for r in rows if r['bracket']==b], sources, summary, b)
        for n, rec in part.items():
            inspect.setdefault(n, {'brackets': {}})['brackets'].update(rec['brackets'])
    page = page.replace('</html>', "<script>document.addEventListener('click',e=>{const b=e.target.closest('[data-card]');if(b)window.cardInspect.open(b.dataset.card)});</script></html>")
    (a.out/'report.html').write_text(attach(page, inspect),encoding='utf8')
    # Refuse a structurally incomplete report before it can be staged.
    from report_validation import validate_report
    for b in brackets:
        validate_report(a.out, names, bracket=b)

if __name__=='__main__':main()
