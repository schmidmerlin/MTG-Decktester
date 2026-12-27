"""Build a focused single-bracket report from a randomswap result directory."""
import argparse
import csv
import html
import json
from pathlib import Path
from card_inspect import attach

METRICS = ("overall", "drawn", "played", "t4", "tutored")


def number(v):
    return float(v) if v not in ("", None) else None


def inspect_data(rows, sources, summary, bracket):
    result = {}
    for row in rows:
        name = row["card"]
        metrics = {}
        for m in METRICS:
            metrics[m.title()] = {k: number(row.get(m+"_"+k)) for k in ("n", "wins", "wr", "lo", "hi")}
        view = dict(metrics=metrics, rank_sum=number(row.get("rank_sum")),
                    ranks={m.title(): number(row.get(m+"_rank")) for m in ("drawn","played","t4")},
                    sources=[s for s in sources if s["bracket"] == bracket and s["card"] == name],
                    ordinals=[o for o in summary.get("draw_ordinal_histograms", [])
                              if o["bracket"] == bracket and o["card"] == name],
                    extra="Origin: "+row["origin"]+" · Category: "+row["category"])
        for c in summary.get("comparison", []):
            if c["card"] == name:
                v = c.get("gc_replacement", {})
                view["comparison"] = c["status"] + (f' · paired Δ {v["delta_pp"]:+.1f} pp (N={v["n"]})' if v.get("delta_pp") is not None else "")
        result[name] = {"brackets": {bracket: view}}
    return result


def build(run, bracket):
    with (run/"cards.csv").open(encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f) if r["bracket"] == bracket]
    with (run/"sources.csv").open(encoding="utf8") as f:
        sources = list(csv.DictReader(f))
    for s in sources:
        s["n"] = int(s["n"])
        s["wr"] = number(s["wr"])
    summary = json.loads((run/"summary.json").read_text())
    data = inspect_data(rows, sources, summary, bracket)
    esc = html.escape
    def pct(v):
        return "" if v is None else f"{v:.1f}%"
    colors={"Land":("#E5E7EB","#B8C0CC"),"Mana/Ramp":("#D5EAD6","#93C59A"),
            "Interaction/Protection":("#E7DDF3","#BA9FD5"),"Creature":("#FFF1D6","#E7C280"),
            "Utility":("#DCE9F4","#9BBFDF"),"Commander":("#FFE3AC","#E5BA63"),
            "Game Changer":("#DCE9F4","#9BBFDF"),"Deck card":("#DCE9F4","#9BBFDF")}
    body = []
    for r in rows:
        name = esc(r["card"], quote=True)
        cells = [r["origin"], r["category"]]
        for m in ("drawn", "played", "t4"):
            cells.extend([pct(number(r[m+"_wr"])), r[m+"_n"]])
        cells.append(r.get("rank_sum") or "")
        color=colors.get(r["category"],("#DCE9F4","#9BBFDF"))[int(r["origin"] in ("GC candidate","Testboard"))]
        body.append('<tr style="background:'+color+'"><td><button class="inspect-link" data-card="'+name+'">'+name+
                    '</button></td>'+''.join('<td>'+esc(str(x))+'</td>' for x in cells)+'</tr>')
    headers = ["Card", "Origin", "Category", "Drawn WR", "Drawn N", "Played WR",
               "Played N", "T4 WR", "T4 N", "Rank sum"]
    comparison = ""
    if summary.get("comparison"):
        comparison = "<h2>GC swap comparison</h2><p>Paired deck WR difference in percentage points. Intervals are approximate 95% paired intervals.</p><table><tr><th>Card</th><th>Status</th><th>GC swap N</th><th>GC swap Δ</th></tr>"
        for c in summary["comparison"]:
            def effect(k):
                v=c.get(k,{})
                if v.get("delta_pp") is None:return ["",""]
                return [str(v["n"]),f'{v["delta_pp"]:+.1f} [{v["lo"]:+.1f}, {v["hi"]:+.1f}]']
            vals=[c["status"],*effect("gc_replacement")]
            comparison+='<tr><td><button class="inspect-link" data-card="'+esc(c["card"],quote=True)+'">'+esc(c["card"])+'</button></td>'+''.join('<td>'+esc(v)+'</td>' for v in vals)+'</tr>'
        comparison+="</table>"
    page = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Single bracket</title><style>
html{-webkit-text-size-adjust:none;text-size-adjust:none}
body{font:15px system-ui;color:#202124;margin:24px;width:max-content;min-width:900px}
table{border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{border:1px solid #ccd2d9;padding:6px 10px;white-space:nowrap}
th{background:#263849;color:white;cursor:pointer;position:sticky;top:0}
button,input{font:inherit}.inspect-link{border:0;background:none;color:#174f87;text-decoration:underline;cursor:pointer}
p{max-width:950px}
</style></head><body><h1>"""+esc(summary.get("report_title","Aragorn · "+bracket))+"""</h1>
<p>"""+esc(summary.get("description","Latest exploratory cohort. Includes the reference and five-card swap variants. Conditional card results describe this pooled cohort."))+""" Select a card to inspect
its metrics, intervals, access sources and available draw ordinals.</p>
<p>Outcomes · """+esc(str({k:v for k,v in summary["outcomes"].items() if k.startswith(bracket)}))+"""</p>
<label>Search <input id="search-card"></label>
<table id="cards"><thead><tr>"""+"".join("<th>"+esc(h)+"</th>" for h in headers)+"""</tr></thead><tbody>"""+"".join(body)+"""</tbody></table>
<script>
document.addEventListener('click',e=>{const b=e.target.closest('[data-card]');if(b)window.cardInspect.open(b.dataset.card)});
const t=document.querySelector('#cards tbody');let last=-1,asc=true;
document.querySelector('#search-card').oninput=e=>{for(const r of t.rows)r.hidden=!r.cells[0].innerText.toLowerCase().includes(e.target.value.toLowerCase())};
document.querySelectorAll('#cards th').forEach((h,i)=>h.onclick=()=>{asc=last===i?!asc:true;last=i;let rows=[...t.rows];rows.sort((a,b)=>{
 let x=a.cells[i].innerText,y=b.cells[i].innerText;if(!x||!y)return x?-1:y?1:0;
 let nx=Number(x.replace('%','')),ny=Number(y.replace('%',''));
 return (Number.isFinite(nx)&&Number.isFinite(ny)?nx-ny:x.localeCompare(y))*(asc?1:-1)});
 rows.forEach(r=>t.append(r))});
</script></body></html>"""
    page=page.replace("</body>",comparison+"</body>")
    return attach(page, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--bracket", choices=("B3", "B4"), required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(build(a.run, a.bracket), encoding="utf8")
