"""Shared, offline-data card inspector for generated HTML reports.

Only the image is fetched by the browser, after inspection is requested.
"""
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def image_index():
    path = ROOT / "baseline_v06/engine/cards.json"
    if not path.exists():
        return {}
    result = {}
    for name, card in json.loads(path.read_text(encoding="utf8")).items():
        faces = card.get("card_faces") or [card]
        images = [f.get("image_uris", {}).get("normal") for f in faces]
        if not any(images):
            images = [card.get("image_uris", {}).get("normal")]
        result[name] = [u for u in images if u]
    pool = ROOT / "projects/aragorn/gc_pool.json"
    if pool.exists():
        for card in json.loads(pool.read_text(encoding="utf8"))["cards"]:
            if result.get(card["name"]):
                continue
            faces = card.get("card_faces") or [card]
            urls = [f.get("image_uris", {}).get("normal") for f in faces]
            if not any(urls):
                urls = [card.get("image_uris", {}).get("normal")]
            result[card["name"]] = [u for u in urls if u]
    return result


def attach(page, cards):
    """cards maps exact name to {brackets: {B4: {metrics, sources, ordinals}}, ...}."""
    images = image_index()
    data = {}
    for name, record in cards.items():
        data[name] = dict(record, images=images.get(name, []),
                          scryfall="https://scryfall.com/search?q=" + quote('!"' + name + '"'))
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    panel = """
<style>
#card-inspector{border:1px solid #9da8b5;border-radius:10px;padding:20px;max-width:950px;color:#202124;background:white}
#card-inspector::backdrop{background:#0006}
#card-inspector .inspect-layout{display:flex;gap:22px;align-items:flex-start}
#card-inspector img{width:250px;height:auto;border-radius:12px}
#card-inspector table{border-collapse:collapse;min-width:0}
#card-inspector th,#card-inspector td{border:1px solid #ccd2d9;padding:5px 9px;text-align:left;position:static}
#card-inspector .track{position:relative;width:185px;height:15px;background:#edf0f3;border-radius:4px}
#card-inspector .interval{position:absolute;top:5px;height:5px;background:#718096}
#card-inspector .point{position:absolute;top:2px;width:9px;height:11px;background:#176b9b;border-radius:50%;transform:translateX(-50%)}
#card-inspector button{cursor:pointer;font:inherit}
.inspect-link{cursor:pointer;border:0;background:transparent;color:#174f87;text-decoration:underline;font:inherit}
</style>
<dialog id="card-inspector"><form method="dialog"><button style="float:right">Close</button></form>
<h2 id="inspect-name"></h2><div class="inspect-layout"><aside id="inspect-image"></aside>
<div id="inspect-data"></div></div></dialog>
<script id="inspect-json" type="application/json">""" + payload + """</script>
<script>
(()=>{
const records=JSON.parse(document.getElementById('inspect-json').textContent);
const dialog=document.getElementById('card-inspector');
const el=(tag,text)=>{const n=document.createElement(tag);if(text!=null)n.textContent=text;return n};
const pct=x=>x==null?'—':Number(x).toFixed(1)+'%';
function open(name){
 const r=records[name];if(!r)return false;
 document.getElementById('inspect-name').textContent=name;
 const image=document.getElementById('inspect-image'),body=document.getElementById('inspect-data');
 image.replaceChildren();body.replaceChildren();
 const img=el('img');img.alt=name;img.loading='lazy';
 const urls=r.images.length?r.images:['https://api.scryfall.com/cards/named?exact='+encodeURIComponent(name)+'&format=image&version=normal'];
 let face=0;img.src=urls[0];img.onerror=()=>{img.hidden=true};image.append(img);
 if(urls.length>1){const swap=el('button','Turn card');swap.onclick=()=>{face=(face+1)%urls.length;img.hidden=false;img.src=urls[face]};image.append(swap)}
 const link=el('a','View on Scryfall');link.href=r.scryfall;link.target='_blank';link.rel='noopener';image.append(el('p'),link);
 for(const [bracket,view] of Object.entries(r.brackets||{})){
  body.append(el('h3',bracket));
  const table=el('table'),head=el('tr');for(const h of ['Metric','WR / N','95% Wilson interval'])head.append(el('th',h));table.append(head);
  for(const [label,m] of Object.entries(view.metrics||{})){
   if(!m||m.n==null)continue;
   const row=el('tr');row.append(el('td',label));const td=el('td',pct(m.wr)+' ('+m.n+')');
   if(m.wr!=null){
    const track=el('div');track.className='track';
    if(m.lo!=null&&m.hi!=null){const ci=el('span');ci.className='interval';ci.style.left=m.lo+'%';ci.style.width=(m.hi-m.lo)+'%';track.append(ci)}
    const dot=el('span');dot.className='point';dot.style.left=m.wr+'%';track.append(dot);td.append(track)
   }
   row.append(td,el('td',m.lo==null?'—':pct(m.lo)+' – '+pct(m.hi)));table.append(row)
  }
  body.append(table);
  if(view.rank_sum!=null)body.append(el('p','Rank sum: '+view.rank_sum));
  if(view.ranks)body.append(el('p','Metric ranks · '+Object.entries(view.ranks).map(([k,v])=>k+': '+(v??'—')).join(' · ')));
  if(view.comparison)body.append(el('p',view.comparison));
  if(view.sources&&view.sources.length){body.append(el('h4','First access sources'));const ul=el('ul');
   for(const s of view.sources)ul.append(el('li',s.origin+(s.source?' · '+s.source:'')+' · N='+s.n+(s.wr==null?'':' · '+pct(s.wr))));body.append(ul)}
  if(view.ordinals&&view.ordinals.length){body.append(el('h4','First draw ordinal'));const ul=el('ul');
   for(const o of view.ordinals)ul.append(el('li',o.origin+' · '+Object.entries(o.counts).map(([k,v])=>k+': '+v).join(', ')));body.append(ul)}
  if(view.extra)body.append(el('p',view.extra));
 }
 dialog.showModal();return true;
}
window.cardInspect={open};
})();
</script>
"""
    if "</body>" in page:
        return page.replace("</body>", panel + "</body>", 1)
    if "</html>" in page:
        return page.replace("</html>", panel + "</html>", 1)
    return page + panel
