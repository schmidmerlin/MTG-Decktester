"""Combined B3/B4 Drawn ranks for the frozen Alpha random-swap cohorts."""
import argparse
import csv
import json
import sys
from fractions import Fraction
from html import escape
from pathlib import Path
from .audit import ROOT, HERE

def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))

def write(path,rows,fields=None):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)

def rank(values):
    return {n:1+sum(v>val for v in values.values()) for n,val in values.items()}

def build(b3,b4,protection,out):
    out.mkdir(parents=True,exist_ok=False)
    original=[read(b3),read(b4)]
    data=[{r['card']:r for r in rs if r['category']!='Land'} for rs in original]
    assert set(data[0])==set(data[1])
    policy=json.loads(protection.read_text())
    protected=set(policy['protected'])
    names=set(data[0])
    ranks=[]
    for d in data:
        values={n:Fraction(int(r['drawn_wins']),int(r['drawn_n'])) for n,r in d.items()
                if int(r['drawn_n'])>=20 and r['origin']!='Commander'}
        ranks.append(rank(values))
    results=[]
    for n in sorted(names):
        a,b=[d[n] for d in data]
        status=('Commander' if a['origin']=='Commander' else 'IN' if a['origin']=='Testboard'
                else 'Protected' if n in protected else 'OUT eligible')
        r=dict(card=n,origin=a['origin'],category=a['category'],status=status,
               protection_reason='; '.join(policy['protected'].get(n,{}).get('reasons',[])))
        for label,src,rk in zip(('b3','b4'),(a,b),ranks):
            r[label+'_drawn_rank']=rk.get(n,'')
            for m in ('drawn','played','t4'):
                for k in ('n','wins','wr','lo','hi'):r[f'{label}_{m}_{k}']=src[m+'_'+k]
        r['drawn_rank_sum']=sum(x[n] for x in ranks) if all(n in x for x in ranks) else ''
        results.append(r)
    results.sort(key=lambda r:(r['drawn_rank_sum'] if r['drawn_rank_sum']!='' else 9999,r['card']))
    prev=None
    for i,r in enumerate(results,1):
        v=r['drawn_rank_sum']
        if v=='':r['combined_rank']='';continue
        if v!=prev:place,prev=i,v
        r['combined_rank']=place
    write(out/'ranking.csv',results)
    pairs=[]
    for inc in results:
        if inc['status']!='IN' or inc['drawn_rank_sum']=='':continue
        for cut in results:
            if cut['status']!='OUT eligible' or cut['drawn_rank_sum']=='':continue
            pairs.append(dict(incoming=inc['card'],out=cut['card'],
               in_rank_sum=inc['drawn_rank_sum'],out_rank_sum=cut['drawn_rank_sum'],
               rank_gain=cut['drawn_rank_sum']-inc['drawn_rank_sum']))
    pairs.sort(key=lambda r:(-r['rank_gain'],r['incoming'],r['out']))
    prev=None
    for i,r in enumerate(pairs,1):
        if r['rank_gain']!=prev:place,prev=i,r['rank_gain']
        r['pair_rank']=place
    write(out/'possible_swaps.csv',pairs)
    combined=[r for rs in original for r in rs if r['card'] in names]
    write(out/'cards.csv',combined)
    (out/'sources.csv').write_text('bracket,card,origin,source,n,wr\n')
    (out/'composition.csv').write_text('bracket,metric,count,n,wr\n')
    summary=dict(report_title='Gandalf · B3 + B4 nonland ranking',
       technical_limits={'B3':53,'B4':94},unmeasured_metrics=['tutored'],outcomes={'B3':'12,347 valid; 53 limits','B4':'17,506 valid; 94 limits'},
       cards=len(results),ranked=sum(r['drawn_rank_sum']!='' for r in results),
       eligible_out=sum(r['status']=='OUT eligible' for r in results),
       method='Competition ranks by Drawn WR within shared nonlands, N>=20, excluding commander; sum B3+B4 ranks, lower is better.',
       sources=['alpha-random-b3-300','alpha-random-b4-300','alpha/cut_protection.json'],
       limitations='Exploratory 2+1 swaps. Pair ranks are hypothetical rank gaps, not tested pair effects.')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (out/'run.json').write_text(json.dumps(dict(source_paths=[
      'docs/reports/gandalf/alpha-random-b3-300/cards.csv',
      'docs/reports/gandalf/alpha-random-b4-300/cards.csv',
      'projects/gandalf/alpha/cut_protection.json'],minimum_n=20,
      ranking=summary['method']),indent=2)+'\n')
    (out/'selection.json').write_text(json.dumps(dict(protected=sorted(protected),
       incoming=[r['card'] for r in results if r['status']=='IN'],
       eligible_out=[r['card'] for r in results if r['status']=='OUT eligible']),indent=2)+'\n')
    sys.path.insert(0,str(ROOT/'tools'))
    from single_bracket_view import inspect_data
    from card_inspect import attach
    from render_report_shell import COLORS
    from report_validation import validate_report
    inspector={}
    for label,rs in zip(('B3','B4'),original):
        views=inspect_data([r for r in rs if r['card'] in names],[],{},label)
        for n,v in views.items():
            inspector.setdefault(n,{'brackets':{}})['brackets'].update(v['brackets'])
    def cell(v):return '<td>'+escape(str(v if v is not None else ''))+'</td>'
    def fmt(v):return '' if v=='' else f'{float(v):.1f}%'
    body=[]
    for r in results:
        n=r['card']
        for b in ('b3','b4'):
            inspector[n]['brackets'][b.upper()]['extra']+=f" · {r['status']} · Drawn rank {r[b+'_drawn_rank'] or '—'}"
        color=COLORS.get(r['category'],COLORS['Utility'])[r['origin']=='Testboard']
        row=cell(r['combined_rank'])+cell(r['drawn_rank_sum'])
        row+=f'<td><button class="inspect-link" data-card="{escape(n,quote=True)}">{escape(n)}</button></td>'
        row+=cell(r['status'])+cell(r['category'])
        for b in ('b3','b4'):
            row+=cell(r[b+'_drawn_rank'])
            for m in ('drawn','played','t4'):
                row+=cell(fmt(r[b+'_'+m+'_wr']))+cell(r[b+'_'+m+'_n'])
        body.append(f'<tr style="background:{color}" data-status="{r["status"]}">{row}</tr>')
    pairbody=['<tr>'+''.join(cell(p[k]) for k in ('pair_rank','incoming','out','rank_gain','in_rank_sum','out_rank_sum'))+'</tr>' for p in pairs]
    heads=['Combined rank','Rank sum','Card','Status','Category']
    for b in ('B3','B4'):
        heads += [b+' Drawn rank']+[b+' '+m+' '+k for m in ('Drawn','Played','T4') for k in ('WR','N')]
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf nonland B3/B4 ranking</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:15px system-ui;margin:24px;color:#17202a;width:max-content;min-width:900px}p{max-width:1050px}table{border-collapse:collapse}th,td{padding:6px 10px;border:1px solid #bbb;white-space:nowrap}th{background:#263849;color:white;cursor:pointer}input,select{font:inherit;padding:6px}</style>
<h1>Gandalf · B3 + B4 nonland ranking</h1>
<p>Drawn WR ranks are calculated within the same 85 nonland cards in each bracket, with N ≥ 20. Rank sum = B3 Drawn rank + B4 Drawn rank. Lower is better. Ties use competition ranks. Commander is unranked.</p>
<p>Source: Alpha 2+1 random swaps. Card WRs are conditional on access. Protected cards are shown and excluded from possible cuts. The pair table contains hypothetical rank gaps, not observed one-for-one effects.</p>
<p><a href="ranking.csv">Combined rankings</a> · <a href="possible_swaps.csv">Possible swaps</a> · <a href="cards.csv">Source metrics</a> · <a href="summary.json">Method</a></p>
<label>Search <input id="search"></label> <label>Status <select id="status"><option>All</option><option>IN</option><option>OUT eligible</option><option>Protected</option><option>Commander</option></select></label>
<h2>Cards</h2><table id="cards"><thead><tr>'''+''.join('<th tabindex="0">'+h+'</th>' for h in heads)+'''</tr></thead><tbody>'''+''.join(body)+'''</tbody></table>
<h2>Possible swaps</h2><p>Rank gain = OUT rank sum − IN rank sum. Positive values favour the incoming card. These pairs were not tested individually.</p>
<table id="pairs"><thead><tr>'''+''.join('<th tabindex="0">'+h+'</th>' for h in ('Pair rank','IN','OUT','Rank gain','IN sum','OUT sum'))+'''</tr></thead><tbody>'''+''.join(pairbody)+'''</tbody></table>
<script>
const q=document.querySelector('#search'),s=document.querySelector('#status');
function filter(){for(const r of document.querySelector('#cards tbody').rows)r.hidden=!(r.innerText.toLowerCase().includes(q.value.toLowerCase())&&(s.value==='All'||r.dataset.status===s.value))}
q.oninput=filter;s.onchange=filter;
document.querySelectorAll('table').forEach(t=>{let last=-1,asc=true;[...t.tHead.rows[0].cells].forEach((h,i)=>{function sort(){asc=last===i?!asc:true;last=i;let b=t.tBodies[0],rs=[...b.rows];rs.sort((a,c)=>{let x=a.cells[i].innerText.trim(),y=c.cells[i].innerText.trim();if(!x||!y)return x?-1:y?1:0;let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));return (Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))*(asc?1:-1)});rs.forEach(r=>b.append(r))}h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}})});
document.addEventListener('click',e=>{let b=e.target.closest('[data-card]');if(b&&window.cardInspect)window.cardInspect.open(b.dataset.card)});
</script></html>'''
    (out/'report.html').write_text(attach(page,inspector))
    for b in ('B3','B4'):
        validate_report(out,[r['card'] for r in data[0].values()],bracket=b)
    return results,pairs

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('b3','b4','protection','out'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();build(a.b3,a.b4,a.protection,a.out)
