"""Render the completed Gandalf throughput experiment without rerunning games."""
import csv
import html
import json
from pathlib import Path


def render(root):
    root = Path(root)
    m = json.loads((root/"manifest.json").read_text())
    regression = json.loads((root/"regression.json").read_text())
    with (root/"cards.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    incoming = set(m["candidates"])
    removed = {n for v in m["variants"] for n in v["removed"]}
    def esc(x):
        return html.escape(str(x), quote=True)
    def num(x, digits=1):
        return f"{float(x):.{digits}f}" if x != "" else "—"
    body = []
    for r in rows:
        name = r["card"]
        group = "IN" if name in incoming else "Commander" if name == "Gandalf, Party Guest" else "OUT tested" if name in removed else "Main"
        cells = [esc(name), group]
        for kind in ("drawn", "played", "t4"):
            cells += [num(r[kind+"_wr"]), r[kind+"_n"]]
        cells += [num(r["model_pp"], 2), num(r["stability_lo_pp"], 2), num(r["stability_hi_pp"], 2), r["variant_changes"], r.get("rank_sum") or "—"]
        body.append("<tr class=\""+group.replace(" ","-")+"\">"+"".join("<td>"+str(v)+"</td>" for v in cells)+"</tr>")
    headers = ["Card","Pool","Drawn WR %","Drawn N","Played WR %","Played N","T4 WR %","T4 N",
               "Model pp","Stability low","Stability high","Variants changed","Rank sum"]
    text = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf B3 N500</title>
<style>body{font:15px system-ui;margin:2rem;color:#17212b}table{border-collapse:collapse;width:100%}
th,td{padding:.4rem .6rem;border-bottom:1px solid #ddd;text-align:right;white-space:nowrap}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{cursor:pointer;background:#e8edf4;position:sticky;top:0}tr.IN{background:#d9e9ff}tr.OUT-tested{background:#f5eee8}
input{padding:.5rem;width:24rem;max-width:90%}.scroll{overflow:auto}small{color:#526171}</style>
<h1>Gandalf B3 · Three-swap N500</h1>
<p>26 variants × 500 games. Three nonland cards in and out. Each incoming card occurs in three variants.
12,888 decided games, 112 limits excluded. Shared seeds and balanced B3 opponents.</p>
<p>Drawn counts natural access and fetches, once per card per game. Selection and tutor access do not count.
Model values are regularised composition associations in percentage points, not causal swap effects.
The 60 shared-seed bootstrap repetitions measure stability conditional on the selected variants.</p>
<p><a href="cards.csv">Card data</a> · <a href="regression.json">Model settings</a></p>
<label>Filter cards <input id="filter" placeholder="Card name or pool"></label>
<div class="scroll"><table><thead><tr>"""
    text += "".join("<th>"+esc(h)+"</th>" for h in headers)
    text += "</tr></thead><tbody>"+"".join(body)+"</tbody></table></div>"
    text += """<script>
const table=document.querySelector('table'), body=table.tBodies[0];let last=-1, asc=true;
document.querySelector('#filter').oninput=e=>{let q=e.target.value.toLowerCase();for(let r of body.rows)r.hidden=!r.innerText.toLowerCase().includes(q)};
Array.from(table.tHead.rows[0].cells).forEach((h,i)=>h.onclick=()=>{asc=last===i?!asc:true;last=i;
let rows=Array.from(body.rows);rows.sort((a,b)=>{let x=a.cells[i].innerText,y=b.cells[i].innerText;
let nx=Number(x),ny=Number(y),v=(i>=2&&x!=='—'&&y!=='—')?nx-ny:x.localeCompare(y);
return asc?v:-v});rows.forEach(r=>body.appendChild(r))});
</script></html>"""
    (root/"report.html").write_text(text)


if __name__ == "__main__":
    import sys
    render(sys.argv[1])
