"""Prepare the single-bracket public report and reproducible result bundle."""
import argparse,csv,gzip,html,json,shutil,sys,re
from collections import Counter,defaultdict
from pathlib import Path
import run_accepted_exploratory as r
sys.path.insert(0,str(r.ROOT/'tools'))
from single_bracket_view import build

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--dest',type=Path,required=True)
    p.add_argument('--pages',type=Path,required=True)
    p.add_argument('--regression',type=Path,required=True)
    a=p.parse_args();run=a.run.resolve();dest=a.dest.resolve();pages=a.pages.resolve()
    cfg=json.loads((run/'run.json').read_text())
    if cfg['status']!='finished' or cfg['outcomes'].get('error',0):raise ValueError('Incomplete run')
    dest.mkdir(parents=True,exist_ok=False);pages.mkdir(parents=True,exist_ok=False)
    report=run/'report'
    summary=json.loads((report/'summary.json').read_text())
    summary.update(report_title='Aragorn · B4 exploratory swaps',
      description='Eight cards exchanged per variant, with the land-capable count held constant. '
      'All 120 variants use the same B4 opponent model. Results pool valid games from this cohort only. '
      'Cards are not assigned to fixed swap pairs. Conditional win rates are descriptive.')
    (report/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,separators=(',',':')))
    page=build(report,'B4')
    reg=json.loads((a.regression/'regression.json').read_text())
    models={x['card']:x for x in reg['cards']}

    esc=html.escape
    with (report/'cards.csv').open() as f:rows=[x for x in csv.DictReader(f) if x['bracket']=='B4']
    # Situationality is a review flag only. Played and Drawn select different
    # game sets, so their difference cannot establish a causal effect.
    for x in rows:
        m=models.get(x['card'],{})
        x['model_tag']=m.get('tag','Unassessed')
        x['model_effect_pp']=m.get('effect_pp')
        x['model_relative_effect']=m.get('relative_effect')
        x['model_lo_pp']=m.get('lo_pp');x['model_hi_pp']=m.get('hi_pp')
        dn=int(x['drawn_n']);pn=int(x['played_n'])
        dw=float(x['drawn_wr']) if x['drawn_wr'] else None
        pw=float(x['played_wr']) if x['played_wr'] else None
        x['situational_review']='Review' if dn>=100 and (pn<0.35*dn or
            (pn>=20 and dw is not None and pw is not None and abs(dw-pw)>25*reg['reference_wr'])) else ''
    byname={x['card']:x for x in rows}
    def add_model(match):
        name=html.unescape(match.group(2));x=byname[name]
        return match.group(1)[:-5]+'<td>'+html.escape(x['model_tag'])+'</td><td>'+html.escape(x['situational_review'])+'</td></tr>'
    page=re.sub(r'(<tr style="background:[^"]+"><td><button class="inspect-link" data-card="([^"]+)"[^>]*>.*?</tr>)',add_model,page)
    page=page.replace('</tr></thead><tbody>', '<th>Model tag</th><th>Situational review</th></tr></thead><tbody>',1)
    low=[x for x in rows if x['origin']!='Commander' and x['coverage_target_met']!='True']
    def table(path,headers,keys):
        with path.open() as f:items=list(csv.DictReader(f))
        return '<table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
          '<tr>'+''.join('<td>'+esc(str(x[k]))+'</td>' for k in keys)+'</tr>' for x in items if x.get('bracket')=='B4')+'</tbody></table>'
    composition=table(report/'composition.csv',['Bracket','Count type','Count','N','Wins','WR %'],
                      ['bracket','metric','count','n','wins','wr'])
    extra='<p>Coverage target · Drawn N ≥ 100 and T4 N ≥ 40. '+str(len(low))+' non-commander rows remain below target. See cards.csv for individual flags.</p>'
    extra+='<p>Results · <a href="cards.csv">Cards CSV</a> · <a href="sources.csv">Access sources</a> · <a href="summary.json">Summary</a> · <a href="composition.csv">Composition</a> · <a href="variants.csv">Variants</a></p>'
    extra+='<p>Model tags use regularised logistic regression with seat and opponent mix. '
    extra+='These are exploratory associations, not causal effects. The review flag checks '
    extra+='low usage or a large Drawn/Played difference and requires qualitative review. '
    extra+='<a href="regression.csv">Model estimates</a> · <a href="regression.json">Model settings</a></p>'
    extra+='<p>Simulation limits · Aven Mindcensor has no explicit opponent searches to restrict. '
    extra+='Delney repeats selected triggers only. Ragavan tracks Treasure but cannot cast an opponent’s exiled card. '
    extra+='Treat these results as incomplete for those abilities.</p>'
    extra+='<h2>Deck composition</h2><p>Counts refer to the starting 99. Ramp includes registered accelerators and the specified treasure and ritual sources. Counts may overlap with creatures.</p>'+composition
    page=page.replace('</body>',extra+'''
    <script>document.querySelectorAll('table:not(#cards) th').forEach((h,i)=>{let asc=true;h.style.cursor='pointer';h.onclick=()=>{let t=h.closest('table').tBodies[0],a=[...t.rows];a.sort((x,y)=>{let p=x.cells[i].innerText,q=y.cells[i].innerText;return (Number.isFinite(+p)&&Number.isFinite(+q)?p-q:p.localeCompare(q))*(asc?1:-1)});a.forEach(r=>t.append(r));asc=!asc}})</script></body>''')
    (dest/'report.html').write_text(page,encoding='utf8')
    for name in ['cards.csv','sources.csv','summary.json','composition.csv','selection.json']:
        shutil.copy2(report/name,dest/name)
    shutil.copy2(run/'run.json',dest/'run.json')
    for name in ['regression.csv','regression.json']:shutil.copy2(a.regression/name,dest/name)
    with (dest/'cards.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    # Store compact per-variant outcomes for checking selection effects.
    counts=defaultdict(Counter)
    with (run/'games.jsonl').open() as f:
        for line in f:
            x=json.loads(line);counts[x['variant']][x['outcome']]+=1
    with (dest/'variants.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['variant','win','loss','draw','limit','error','wr'])
        for v,c in sorted(counts.items()):
            n=c['win']+c['loss']+c['draw']
            w.writerow([v,*[c[k] for k in ['win','loss','draw','limit','error']],100*c['win']/n if n else ''])
    (dest/'README.md').write_text(
      '# B4 expanded exploratory run\n\n'
      f"{cfg['games_completed']} attempts, outcomes {cfg['outcomes']}. "
      f"{len(low)} non-commander rows below coverage target.\n\n"
      'The source cohort and its sample extension share the same selection and pilot revision. '
      'See run.json for provenance. The first failed run is excluded. '
      'No GC count restriction was applied. Conditional rates do not estimate causal card effects. '
      'No deck changes are approved by this report.\n',encoding='utf8')
    for file in dest.iterdir():
        if file.name!='README.md':shutil.copy2(file,pages/file.name)
    # Preserve full game-level evidence in the repository only. Pages gets no raw logs.
    raw=dest/'raw';raw.mkdir()
    with (run/'games.jsonl').open('rb') as src:
        part=0
        while True:
            chunk=[src.readline() for _ in range(4800)]
            chunk=[line for line in chunk if line]
            if not chunk:break
            with gzip.open(raw/f'games-{part:02d}.jsonl.gz','wb',compresslevel=6) as out:
                out.writelines(chunk)
            part+=1
    with (dest/'README.md').open('a',encoding='utf8') as out:
        out.write('Full game records are in raw/*.jsonl.gz. Decompress in filename order.\n')
    print('Published bundle prepared',dest,'low coverage',len(low))

if __name__=='__main__':main()
