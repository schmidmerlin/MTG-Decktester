"""Render focused bracket comparison views from an existing Contrast summary."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

METRICS = ("drawn", "played", "t4")
MIN_N = 20


def bracket_rank_sums(cards):
    """Competition ranks by observed WR within each bracket, independently."""
    result = {r["card"]: {} for r in cards}
    for bracket in ("b3", "b4"):
        ranks = {}
        for metric in METRICS:
            scores = {}
            for card in cards:
                prefix = f"{metric}_{bracket}"
                n, wins = card.get(prefix + "_n", 0), card.get(prefix + "_wins", 0)
                if n >= MIN_N:
                    scores[card["card"]] = Fraction(wins, n)
            ranks[metric] = {
                name: 1 + sum(other > score for other in scores.values())
                for name, score in scores.items()
            }
        for card in cards:
            name = card["card"]
            parts = [ranks[m].get(name) for m in METRICS]
            result[name][bracket] = sum(parts) if all(x is not None for x in parts) else None
    return result


def direction(card, metric):
    a, b = (card.get(f"{metric}_{bracket}_standardized") for bracket in ("b3", "b4"))
    if a is None or b is None:
        return "missing", None
    d = a - b
    return ("b3" if d > 1e-10 else "b4" if d < -1e-10 else "equal"), d


def prepare(summary):
    cards = summary["cards"]
    ranks = bracket_rank_sums(cards)
    result = []
    for card in cards:
        entry = {"card": card["card"], "rank_sum": card.get("rank_sum"),
                 "bracket_ranks": ranks[card["card"]], "metrics": {}}
        for metric in METRICS:
            group, delta = direction(card, metric)
            entry["metrics"][metric] = {
                "direction": group, "delta": delta,
                **{b: {k: card.get(f"{metric}_{b}_{k}")
                       for k in ("n", "wins", "wr", "ci_low", "ci_high", "standardized")}
                   for b in ("b3", "b4")},
            }
        result.append(entry)
    return result


def render(summary, source_url=""):
    payload = json.dumps({"cards": prepare(summary), "runs": {
        b: {k: summary["runs"][b].get(k) for k in ("base", "valid", "outcomes")}
        for b in ("B3", "B4")
    }, "source": source_url}, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Bracket Contrast · Focused views</title>
<style>
html{-webkit-text-size-adjust:none;text-size-adjust:none}
body{font:15px system-ui;color:#202124;margin:24px;width:max-content;min-width:900px}
h1{margin-bottom:4px}p{max-width:920px;line-height:1.45}
button,input{font:inherit}button{cursor:pointer}
nav{display:flex;gap:8px;margin:18px 0}nav button{padding:8px 16px;border:1px solid #abb1b7;background:white;border-radius:5px}
nav button[aria-selected=true]{background:#263849;color:white}
table{border-collapse:collapse;font-variant-numeric:tabular-nums;min-width:820px}
th,td{border:1px solid #cbd0d5;padding:6px 10px;white-space:nowrap;text-align:right}
th{background:#eef0f2;cursor:pointer}th:first-child,td:first-child{text-align:left}
td button{border:0;background:none;color:#174f87;text-decoration:underline;text-align:left}
section{margin:20px 0}h2{margin-bottom:8px;font-size:19px}.muted{color:#59636e}.low{color:#865300}
#search{padding:7px;width:280px}dialog{border:1px solid #aab2bc;border-radius:8px;padding:20px}
dialog table{min-width:0}dialog::backdrop{background:#0005}
</style></head><body>
<h1>Bracket Contrast</h1><p class="muted">Focused comparison · same cohort and standardization as the source report.</p>
<p id="bases"></p>
<p>Difference = B3 standardized effect − B4 standardized effect. Positive favours B3 relative to its deck baseline; negative favours B4. The sign describes the observed difference, not statistical significance.</p>
<p><b>B3 / B4 rank sums</b> add the Drawn, Played and T4 WR ranks within each bracket. Lower is better. Each metric needs N ≥ 20; incomplete sums are blank. The underlying Played metric remains part of these sums.</p>
<nav aria-label="Metric views">
<button data-m="drawn" aria-selected="true">Drawn</button>
<button data-m="t4" aria-selected="false">T4</button>
<button data-m="played" aria-selected="false">Played · optional</button>
</nav>
<label>Find card <input id="search" type="search" placeholder="Card name"></label>
<label>Direction <select id="direction-filter"><option value="all">All directions</option><option value="b3">B3 higher</option><option value="b4">B4 higher</option><option value="equal">Equal</option><option value="missing">Insufficient data</option></select></label>
<p id="hint" class="muted"></p><main id="groups"></main>
<p id="source"></p>
<dialog id="detail"><h2 id="detail-title"></h2><div id="detail-body"></div><p><button id="close">Close</button></p></dialog>
<script id="data" type="application/json">""" + payload + """</script>
<script>
const data=JSON.parse(document.getElementById('data').textContent);
const labels={drawn:'Drawn',t4:'T4',played:'Played'};
const groups=[['all','All cards']];
let metric='drawn',sortKey='difference',ascending=false;
const el=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n};
const fmt=(v,d=2)=>v==null?'':Number(v).toFixed(d);
const signed=v=>v==null?'':(v>0?'+':'')+fmt(v);
const effectColour=v=>{if(v==null)return '';let t=v>0?[145,208,157]:[239,151,151],s=Math.min(Math.abs(v)/3,1);return 'rgb('+t.map(c=>Math.round(255+(c-255)*s)).join(',')+')'};
function cell(tr,value){const td=el('td',value==null?'':String(value));tr.append(td);return td}
function detail(card){
 document.getElementById('detail-title').textContent=card.card;
 const body=document.getElementById('detail-body');body.replaceChildren();
 body.append(el('p','Rank sums · B3 '+(card.bracket_ranks.b3??'—')+' / B4 '+(card.bracket_ranks.b4??'—')));
 const table=el('table'),head=el('tr');
 for(const h of ['Metric','B3 WR (N)','B4 WR (N)','B3 std.','B4 std.','Difference'])head.append(el('th',h));
 const thead=el('thead');thead.append(head);table.append(thead);
 const tb=el('tbody');
 for(const m of ['drawn','t4','played']){
  const v=card.metrics[m],r=el('tr');cell(r,labels[m]);
  for(const b of ['b3','b4']){const x=v[b],td=cell(r,x.wr==null?'—':fmt(x.wr,1)+'% ('+x.n+')');if(x.ci_low!=null)td.title='95% Wilson: '+fmt(x.ci_low,1)+'–'+fmt(x.ci_high,1)+'%'}
  for(const b of ['b3','b4']){const td=cell(r,signed(v[b].standardized));td.style.backgroundColor=effectColour(v[b].standardized)}
  cell(r,signed(v.delta));tb.append(r)
 }table.append(tb);body.append(table,el('p','Hover over a WR for its 95% Wilson interval. Played is conditional on the pilot casting the card.','muted'));
 document.getElementById('detail').showModal();
}
function render(){
 const root=document.getElementById('groups');root.replaceChildren();
 const query=document.getElementById('search').value.toLowerCase();
 const directionFilter=document.getElementById('direction-filter').value;
 const matched=data.cards.filter(c=>c.card.toLowerCase().includes(query)&&(directionFilter==='all'||c.metrics[metric].direction===directionFilter));
 document.getElementById('hint').textContent=labels[metric]+' · '+matched.length+' of '+data.cards.length+' cards. N is shown B3 / B4. Select a card for WR, intervals and all effects.';
 for(const [group,label] of groups){
  let cards=matched;
  if(!cards.length)continue;
  const key=c=>sortKey==='card'?c.card:sortKey==='b3'||sortKey==='b4'?c.bracket_ranks[sortKey]:sortKey==='n3'?c.metrics[metric].b3.n:sortKey==='n4'?c.metrics[metric].b4.n:Math.abs(c.metrics[metric].delta??0);
  cards.sort((a,b)=>{let x=key(a),y=key(b);if(x==null||y==null)return x==null?(y==null?a.card.localeCompare(b.card):1):-1;
   let d=typeof x==='string'?x.localeCompare(y):x-y;return (ascending?d:-d)||a.card.localeCompare(b.card)});
  const sec=el('section');sec.append(el('h2',label+' · '+cards.length));
  const table=el('table'),thead=el('thead'),tr=el('tr');
  for(const [k,h] of [['card','Card'],['difference','Difference'],['n3','B3 N'],['n4','B4 N'],['b3','B3 rank sum'],['b4','B4 rank sum']]){
   const th=el('th'),btn=el('button',h+(sortKey===k?(ascending?' ↑':' ↓'):''));
   btn.style='border:0;background:none';btn.onclick=()=>{ascending=sortKey===k?!ascending:k==='card'||k==='b3'||k==='b4';sortKey=k;render()};th.append(btn);tr.append(th)
  }
  thead.append(tr);table.append(thead);const tb=el('tbody');
  for(const c of cards){const r=el('tr'),v=c.metrics[metric],name=cell(r),btn=el('button',c.card);btn.onclick=()=>detail(c);name.append(btn);
   const d=cell(r,signed(v.delta));d.style.backgroundColor=effectColour(v.delta);
   for(const b of ['b3','b4'])cell(r,v[b].n??'');
   for(const b of ['b3','b4'])cell(r,c.bracket_ranks[b]??'');
   tb.append(r)
  }table.append(tb);sec.append(table);root.append(sec)
 }
 if(!matched.length)root.append(el('p','No matching cards.'));
}
document.getElementById('bases').textContent=['B3','B4'].map(b=>b+' '+fmt(data.runs[b].base,1)+'% · '+data.runs[b].valid+' valid games').join('   |   ');
if(data.source){const a=el('a','Original report data');a.href=data.source;document.getElementById('source').append(a)}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{metric=b.dataset.m;sortKey='difference';ascending=false;document.querySelectorAll('nav button').forEach(x=>x.setAttribute('aria-selected',String(x===b)));render()});
document.getElementById('direction-filter').onchange=render;document.getElementById('search').oninput=render;document.getElementById('close').onclick=()=>document.getElementById('detail').close();render();
</script></body></html>"""
    from card_inspect import attach
    inspector = {}
    for card in prepare(summary):
        brackets = {}
        for b in ("b3", "b4"):
            metrics = {m.title(): {k: card["metrics"][m][b].get(k)
                       for k in ("n", "wins", "wr", "ci_low", "ci_high")}
                       for m in METRICS}
            for v in metrics.values():
                v["lo"], v["hi"] = v.pop("ci_low"), v.pop("ci_high")
            brackets[b.upper()] = dict(metrics=metrics, rank_sum=card["bracket_ranks"][b])
        inspector[card["card"]] = dict(brackets=brackets)
    page = page.replace("btn.onclick=()=>detail(c)", "btn.onclick=()=>window.cardInspect.open(c.card)")
    return attach(page, inspector)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summary", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source-url", default="")
    args = p.parse_args()
    summary = json.loads(args.summary.read_text(encoding="utf8"))
    args.out.write_text(render(summary, args.source_url), encoding="utf8")


if __name__ == "__main__":
    main()
