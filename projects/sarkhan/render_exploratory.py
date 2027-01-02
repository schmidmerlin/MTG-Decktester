"""Render the complete adaptive Sarkhan B3 exploration."""
import argparse
import csv
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path
from .audit import HERE
from .report import add_metric, category
from .run_swaps import METRICS
from .run_exploratory import oracle
from .render_swaps import csv_write, ROOT
sys.path.insert(0,str(ROOT/"tools"))
from card_inspect import attach

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run",type=Path,required=True)
    args=p.parse_args()
    state=json.loads((args.run/"state.json").read_text())
    cfg=state["config"]; data=oracle()
    dest=args.run/"report";dest.mkdir(exist_ok=True)
    protected=set(cfg["protected"]); main=set(cfg["baseline"])|{"Sarkhan, Soul Aflame"}
    ins=Counter();outs=Counter()
    compositions={k:{} for k in ("lands","ramp","creatures")}
    for b in state["blocks"]:
        ins.update(b["incoming"]);outs.update(b["outgoing"])
        for k,values in compositions.items():
            n=b["composition"][k]
            values.setdefault(n,Counter()).update(b["outcomes"])
    rows=[]
    for n,c in state["counts"].items():
        row=dict(bracket="B3",card=n,origin="Main" if n in main else "Testboard",
                 category=category(n,data[n]),protected=n in protected,
                 incoming_blocks=ins[n],outgoing_blocks=outs[n])
        for m in METRICS:
            add_metric(row,m,c.get(m+"_n",0),c.get(m+"_wins",0))
        row["tutor_events"]=c.get("tutor_events",0)
        rows.append(row)
    rows.sort(key=lambda r:(r["drawn_wr"] is None,-(r["drawn_wr"] or 0),r["card"].casefold()))
    for m in ("drawn","played","t4"):
        for r in rows:
            r[m+"_rank"]=1+sum(q[m+"_n"]>=20 and q[m+"_wr"]>r[m+"_wr"]
                              for q in rows if q[m+"_wr"] is not None) if r[m+"_n"]>=20 else None
    for r in rows:
        ranks=[r[m+"_rank"] for m in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else None
    csv_write(dest/"cards.csv",rows)
    groups=[]
    for k,values in compositions.items():
        for n,c in sorted(values.items()):
            valid=sum(c.get(o,0) for o in ("win","loss","draw"))
            row=dict(category=k,count=n,valid=valid,wins=c.get("win",0),
                     limits=c.get("limit",0),technical_aborts=c.get("technical_abort",0))
            add_metric(row,"overall",valid,c.get("win",0))
            groups.append(row)
    csv_write(dest/"composition.csv",groups)
    sources=[]
    for r in rows:
        for metric,origin in (("drawn","natural_or_fetch"),("tutored","tutor_to_hand")):
            if r[metric+"_n"]:
                sources.append(dict(bracket="B3",card=r["card"],origin=metric,source=origin,
                                    n=r[metric+"_n"],wins=r[metric+"_wins"],wr=r[metric+"_wr"]))
    csv_write(dest/"sources.csv",sources)
    (dest/"selection.json").write_text(json.dumps(
        [{**{k:b[k] for k in ("incoming","outgoing","deck_hash","composition","outcomes")},
          "valid":sum(b["outcomes"].get(k,0) for k in ("win","loss","draw")),
          "wr":100*b["outcomes"].get("win",0)/max(1,sum(b["outcomes"].get(k,0) for k in ("win","loss","draw")))} for b in state["blocks"]],
        indent=2,ensure_ascii=False)+"\n")
    coverage=[dict(card=n,drawn=state["counts"][n].get("drawn_n",0),
                   t4=state["counts"][n].get("t4_n",0),blocks=ins[n])
              for n in cfg["incoming"]]
    summary=dict(bracket="B3",attempts=state["attempts"],budget=cfg["budget"],
                 outcomes=state["outcomes"],technical_limits=state["outcomes"].get("limit",0)+state["outcomes"].get("technical_abort",0),
                 blocks=len(state["blocks"]),
                 complete_coverage=state["complete_coverage"],coverage=coverage,
                 protected=cfg["protected"],land_protected=True,swaps=cfg["swaps"],
                 selection="Coverage-weighted random incoming cards, random eligible nonland outgoing cards.",
                 interpretation="Exploratory, multiple simultaneous swaps. Conditional card WR is not a causal replacement effect.")
    (dest/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    colors={"Land":("#E5E7EB","#B8C0CC"),"Mana/Ramp":("#D5EAD6","#93C59A"),
            "Interaktion/Schutz":("#E7DDF3","#BA9FD5"),"Kreaturen":("#FFF1D6","#E7C280"),
            "Utility":("#DCE9F4","#9BBFDF"),"Commander":("#FFE3AC","#E5BA63")}
    def cell(r,m):
        v=r[m+"_wr"];n=r[m+"_n"]
        if v is None:return '<td data-v="">–</td>'
        return (f'<td data-v="{v}">{v:.1f}% ({n})<small>{r[m+"_wins"]} Siege · '
                f'95% {r[m+"_lo"]:.1f}–{r[m+"_hi"]:.1f}%</small></td>')
    body=[]
    for r in rows:
        color=colors[r["category"]][r["origin"]=="Testboard"]
        name=escape(r["card"],quote=True)
        body.append(f'<tr style="background:{color}"><td><button class="inspect-link" data-card="{name}">{name}</button></td>'
                    f'<td>{r["origin"]}</td>'+''.join(cell(r,m) for m in METRICS)+
                    f'<td data-v="{r["rank_sum"] or ""}">{r["rank_sum"] or "–"}</td>'
                    f'<td>{r["incoming_blocks"]}/{r["outgoing_blocks"]}</td></tr>')
    h="""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Sarkhan B3 – Exploratory Swaps</title>
<style>html{text-size-adjust:none;-webkit-text-size-adjust:none}body{font:15px system-ui;margin:2rem;color:#202124}
table{border-collapse:collapse}th,td{padding:.5rem;border-bottom:1px solid #bbb;text-align:left;white-space:nowrap}
th,button{cursor:pointer}small{display:block;font-size:11px;color:#444}</style></head><body>
<h1>Sarkhan B3 – Exploratory Swaps</h1>"""
    h+=f'<p>{state["attempts"]} Versuche · {escape(str(state["outcomes"]))} · {len(state["blocks"])} Blöcke.</p>'
    h+=f'<p>Alle {len(cfg["incoming"])} Testboard-Karten, fünf gleichzeitige Swaps. Länder und registrierte geschützte Karten bleiben erhalten. Abdeckung vollständig: {state["complete_coverage"]}.</p>'
    h+='<p>Drawn ist primär. Die Werte beschreiben Partien mit der Karte im Startdeck. Mehrfachswaps erlauben keine isolierte Zuschreibung.</p>'
    h+='<p><a href="cards.csv">Karten</a> · <a href="composition.csv">Deckzusammensetzung</a> · <a href="summary.json">Abdeckung</a> · <a href="sources.csv">Zugriffe</a> · <a href="selection.json">Swap-Auswahl</a> · <a href="analysis.md">Analyse</a></p>'
    h+='<label>Suche <input id="search"></label><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in
          ("Karte","Herkunft","Drawn WR / Drawn N","Played WR / Played N","T4 WR / T4 N","Tutor Draw","Overall","Rank sum","Blöcke rein/raus"))+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    h+="""<script>
document.querySelectorAll('[data-card]').forEach(b=>b.onclick=()=>window.cardInspect.open(b.dataset.card));
const body=document.querySelector('tbody');
document.querySelectorAll('th').forEach((h,i)=>h.onclick=()=>{
 let d=h.dataset.d==='1'?-1:1;h.dataset.d=d;
 [...body.rows].sort((a,b)=>{let x=a.cells[i],y=b.cells[i],u=x.dataset.v,v=y.dataset.v;
 if(u!==undefined&&v!==undefined){if(u==='')return v===''?0:1;if(v==='')return -1;return d*(Number(u)-Number(v))}
 return d*x.textContent.localeCompare(y.textContent)}).forEach(r=>body.append(r));
});
document.querySelector('#search').oninput=e=>[...body.rows].forEach(r=>r.hidden=!r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()));
</script></body></html>"""
    inspect={}
    for r in rows:
        view=dict(metrics={m.title():{k:r[m+"_"+k] for k in ("n","wins","wr","lo","hi")} for m in METRICS},
                  rank_sum=r["rank_sum"],ranks={m:r[m+"_rank"] for m in ("drawn","played","t4")},
                  extra=r["origin"]+" · "+r["category"])
        inspect[r["card"]]={"brackets":{"B3":view}}
    (dest/"report.html").write_text(attach(h,inspect),encoding="utf8")
    print(json.dumps(summary,ensure_ascii=False))

if __name__=="__main__":
    main()
