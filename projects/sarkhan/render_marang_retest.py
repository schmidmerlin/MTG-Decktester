"""Publish the full card table for the fresh Marang B3 retest."""
import json
import sys
from collections import Counter
from html import escape
from .audit import HERE
from .report import add_metric, category, METRICS
from .testboard_pilot import EXTRA
from .render_swaps import csv_write, ROOT
from .run_marang_retest import CARD
sys.path.insert(0,str(ROOT/"tools"))
from card_inspect import attach

def main():
    run=HERE/"results/marang-retest-b3-20270102"
    d=json.loads((run/"run.json").read_text())
    dest=run/"report";dest.mkdir(exist_ok=True)
    valid=[r for r in d["rows"] if r["outcome"] in ("win","loss","draw")]
    diag=[e for r in valid for e in r["diagnostics"]]
    summary=dict(bracket="B3",planned=300,attempts=len(d["rows"]),valid=len(valid),
        outcomes=d["outcomes"],technical_limits=sum(d["outcomes"].get(k,0) for k in ("limit","technical_abort")),
        modes=dict(sum((Counter(r["modes"]) for r in valid),Counter())),
        windows=dict(Counter(e.get("window") for e in diag if e["event"]=="marang_mode")),
        draw_needs=dict(Counter(e.get("need") for e in diag if e["event"]=="marang_mode" and e.get("mode")=="omen")),
        bounce_targets=dict(Counter(len(e["targets"]) for e in diag if e["event"]=="marang_bounce")),
        card=d["counts"][CARD],reference="Marang replaces Shadowspear",
        note="Fresh seeds; policy and sample differ from prior studies. Main list unchanged.")
    (dest/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    (dest/"selection.json").write_text(json.dumps(d["config"],ensure_ascii=False,indent=2)+"\n")
    oracle=json.loads((HERE/"oracle.json").read_text())|EXTRA
    rows=[]
    for n,c in d["counts"].items():
        r=dict(bracket="B3",card=n,origin="Testboard" if n==CARD else "Main",category=category(n,oracle[n]))
        for m in METRICS: add_metric(r,m,c.get(m+"_n",0),c.get(m+"_wins",0))
        r["tutor_events"]=c.get("tutor_events",0)
        rows.append(r)
    for m in ("drawn","played","t4"):
        for r in rows:
            r[m+"_rank"]=1+sum(q[m+"_n"]>=20 and q[m+"_wr"]>r[m+"_wr"]
                              for q in rows if q[m+"_wr"] is not None) if r[m+"_n"]>=20 else None
    for r in rows:
        ranks=[r[m+"_rank"] for m in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else None
    rows.sort(key=lambda r:(r["drawn_wr"] is None,-(r["drawn_wr"] or 0),r["card"]))
    csv_write(dest/"cards.csv",rows)
    csv_write(dest/"sources.csv",[dict(bracket="B3",card=r["card"],source=s,n=r[m+"_n"],
        wins=r[m+"_wins"],wr=r[m+"_wr"]) for r in rows
        for m,s in (("drawn","natural_or_fetch"),("tutored","tutor_to_hand")) if r[m+"_n"]])
    deck=d["config"]["deck"]
    csv_write(dest/"composition.csv",[dict(policy="corrected",
        lands=sum("Land" in oracle[n]["type_line"].split(" // ")[0].split() for n in deck),
        creatures=sum("Creature" in oracle[n]["type_line"].split(" // ")[0].split() for n in deck),
        valid=len(valid),wins=d["outcomes"].get("win",0))])
    colors={"Land":("#E5E7EB","#B8C0CC"),"Mana/Ramp":("#D5EAD6","#93C59A"),
            "Interaktion/Schutz":("#E7DDF3","#BA9FD5"),"Kreaturen":("#FFF1D6","#E7C280"),
            "Utility":("#DCE9F4","#9BBFDF"),"Commander":("#FFE3AC","#E5BA63")}
    def cell(r,m):
        v=r[m+"_wr"]
        return '<td data-v=""></td>' if v is None else (f'<td data-v="{v}">{v:.1f}% ({r[m+"_n"]})'
            f'<small>{r[m+"_wins"]} Siege · 95% {r[m+"_lo"]:.1f}–{r[m+"_hi"]:.1f}%</small></td>')
    body=[]
    for r in rows:
        n=escape(r["card"],quote=True)
        color=colors[r["category"]][r["origin"]=="Testboard"]
        body.append(f'<tr style="background:{color}"><td><button data-card="{n}">{n}</button></td><td>{r["origin"]}</td>'
            +''.join(cell(r,m) for m in METRICS)+f'<td>{r["rank_sum"] or ""}</td></tr>')
    h='''<!doctype html><html lang="de"><meta charset="utf-8"><title>Marang · B3</title>
<style>body{font:15px system-ui;margin:24px;color:#17202a}table{border-collapse:collapse}td,th{padding:7px;border:1px solid #bbb;text-align:left}th,button{cursor:pointer}small{display:block;color:#444}button{background:transparent;border:0;text-decoration:underline;color:inherit}</style>
<h1>Sarkhan B3 · Marang River Regent</h1><p>300 geplante Partien. Marang ersetzt Shadowspear. Die Tabelle zeigt alle Karten der getesteten Variante.</p>'''
    h+=f'<p>Gültig {len(valid)} · Siege {d["outcomes"].get("win",0)} · Remis {d["outcomes"].get("draw",0)} · Limits {d["outcomes"].get("limit",0)}.</p>' 
    h+='<p><a href="cards.csv">Karten</a> · <a href="sources.csv">Zugriffe</a> · <a href="composition.csv">Zusammensetzung</a> · <a href="summary.json">Ergebnisse</a> · <a href="selection.json">Konfiguration</a> · <a href="analysis.md">Analyse</a></p>'
    h+='<label>Suche <input id="search"></label><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ("Karte","Herkunft","Drawn N / WR","Played N / WR","T4 N / WR","Tutor Draw","Overall","Rank sum"))+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    h=''+h+"""<script>
document.querySelectorAll('[data-card]').forEach(b=>b.onclick=()=>window.cardInspect.open(b.dataset.card));
const body=document.querySelector('tbody');
document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{let d=h.dataset.d==='1'?-1:1;h.dataset.d=d;
[...body.rows].sort((a,b)=>{let x=a.cells[i],y=b.cells[i],u=x.dataset.v,v=y.dataset.v;
if(u!==undefined&&v!==undefined){if(u==='')return v===''?0:1;if(v==='')return -1;return d*(Number(u)-Number(v))}
return d*x.textContent.localeCompare(y.textContent)}).forEach(r=>body.append(r));});
document.querySelector('#search').oninput=e=>[...body.rows].forEach(r=>r.hidden=!r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()));
</script></html>"""
    inspect={}
    for r in rows:
        inspect[r["card"]]={"brackets":{"B3":dict(metrics={m.title():{k:r[m+"_"+k] for k in ("n","wins","wr","lo","hi")} for m in METRICS},
              rank_sum=r["rank_sum"],ranks={m:r[m+"_rank"] for m in ("drawn","played","t4")},extra=r["origin"]+" · "+r["category"])}}
    (dest/"report.html").write_text(attach(h,inspect))

if __name__=="__main__": main()
