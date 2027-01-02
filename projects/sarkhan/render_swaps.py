"""Render a combined report from completed, checkpointed B3 arms."""
import argparse
import csv
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path
from .audit import HERE
from .report import add_metric, category
from .run_swaps import baseline, OUTS, METRICS
from .testboard_pilot import EXTRA

ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from card_inspect import attach

def read(path):
    return json.loads(path.read_text())

def csv_write(path, rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def paired(a,b):
    pairs=[(x,y) for x,y in zip(a,b) if x is not None and y is not None]
    return len(pairs), (100*sum(x-y for x,y in pairs)/len(pairs) if pairs else None)

def remora_summary():
    d=HERE/"results/remora-policy-b3-20270102"
    result={}
    for label in ("current","commander_first"):
        games=[json.loads(l) for l in (d/(label+".jsonl")).read_text().splitlines()]
        valid=[g for g in games if g["outcome"] in ("win","loss","draw")]
        casts=[g for g in valid if g["cast_turns"]]
        t1=[g for g in casts if g["cast_turns"][0]==1]
        later=[g for g in casts if g["cast_turns"][0]>1]
        def group(rows):
            return dict(n=len(rows),wins=sum(g["outcome"]=="win" for g in rows),
                        with_draw=sum(bool(g["draw_turns"]) for g in rows),
                        draws=sum(len(g["draw_turns"]) for g in rows),
                        upkeep_paid=sum(u["paid"] for g in rows for u in g["upkeep"]),
                        upkeep_sacrificed=sum(not u["paid"] for g in rows for u in g["upkeep"]))
        result[label]=dict(outcomes=Counter(g["outcome"] for g in games),
                           cast=group(casts),t1=group(t1),later=group(later))
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--run",type=Path,required=True)
    args=ap.parse_args()
    run=args.run
    dest=run/"report"
    dest.mkdir(exist_ok=True)
    files=sorted(run.glob("screen_*.json"))+sorted(run.glob("final_*.json"))
    arms=[read(p) for p in files]
    refs=[read(run/"reference_screen.json"),read(run/"reference_final.json")]
    if len(arms)!=75 or any(len(a["wins"])!=a["config"]["n"] for a in arms+refs):
        raise SystemExit("Incomplete run")
    counts={}
    outcomes=Counter()
    for a in refs+arms:
        outcomes.update(a["outcomes"])
        for n,c in a["counts"].items():
            counts.setdefault(n,Counter()).update(c)
    oracle=read(HERE/"oracle.json")|EXTRA
    main_names=set(baseline())|{"Sarkhan, Soul Aflame"}
    rows=[]
    for n in sorted(counts,key=str.casefold):
        row=dict(card=n,origin="Main" if n in main_names else "Testboard",
                 category=category(n,oracle[n]))
        for m in METRICS:
            add_metric(row,m,counts[n][m+"_n"],counts[n][m+"_wins"])
        row["tutor_events"]=counts[n]["tutor_events"]
        rows.append(row)
    for m in ("drawn","played","t4"):
        for r in rows:
            r[m+"_rank"]=1+sum(q[m+"_n"]>=20 and q[m+"_wr"]>r[m+"_wr"]
                              for q in rows if q[m+"_wr"] is not None) if r[m+"_n"]>=20 else None
    for r in rows:
        ranks=[r[m+"_rank"] for m in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else None
    csv_write(dest/"cards.csv",rows)
    swaps=[]
    for a in arms:
        cfg=a["config"]; n=cfg["incoming"]
        c=a["counts"][n]
        ref=refs[0] if cfg["n"]==40 else refs[1]
        pn,delta=paired(a["wins"],ref["wins"])
        swaps.append(dict(stage="screen" if cfg["n"]==40 else "final",incoming=n,
                          outgoing=cfg["outgoing"],attempts=len(a["wins"]),
                          valid=sum(x is not None for x in a["wins"]),
                          deck_wins=sum(x==1 for x in a["wins"]),
                          paired_n=pn,paired_delta_pp=delta,
                          drawn_n=c.get("drawn_n",0),drawn_wins=c.get("drawn_wins",0),
                          drawn_wr=100*c.get("drawn_wins",0)/c["drawn_n"] if c.get("drawn_n") else None,
                          played_n=c.get("played_n",0),played_wins=c.get("played_wins",0),
                          t4_n=c.get("t4_n",0),t4_wins=c.get("t4_wins",0)))
    csv_write(dest/"swaps.csv",swaps)
    remora=remora_summary()
    summary=dict(bracket="B3",planned=3640,screen_variants=72,final_variants=3,
                 attempts=sum(len(a["wins"]) for a in refs+arms),outcomes=outcomes,
                 selection=read(run/"selection.json"),remora_policy=remora,
                 notes=["Shared seeds correlate variants. Conditional card WR is descriptive.",
                        "Opponent land identity and stun for Magmatic Hellkite are proxies.",
                        "Only completed games enter WR. Limits and technical aborts excluded.",
                        "The baseline is unchanged."])
    (dest/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    headers=["Karte","Herkunft","Drawn","Played","T4","Tutor Draw","Overall","Rangsumme"]
    def cell(r,m):
        v=r[m+"_wr"];n=r[m+"_n"]
        return '<td data-v=""></td>' if v is None else (
            f'<td data-v="{v}">{v:.1f}% ({n})<small>{r[m+"_wins"]} Siege · '
            f'95% {r[m+"_lo"]:.1f}–{r[m+"_hi"]:.1f}%</small></td>')
    colors={"Land":("#E5E7EB","#B8C0CC"),"Mana/Ramp":("#D5EAD6","#93C59A"),
            "Interaktion/Schutz":("#E7DDF3","#BA9FD5"),"Kreaturen":("#FFF1D6","#E7C280"),
            "Utility":("#DCE9F4","#9BBFDF"),"Commander":("#FFE3AC","#E5BA63")}
    body=[]
    for r in rows:
        color=colors[r["category"]][r["origin"]=="Testboard"]
        name=escape(r["card"],quote=True)
        body.append(f'<tr style="background:{color}"><td><button class="inspect-link" data-card="{name}">{name}</button></td>'
                    f'<td>{r["origin"]}</td>'+''.join(cell(r,m) for m in METRICS)+
                    f'<td data-v="{r["rank_sum"] or ""}">{r["rank_sum"] or "–"}</td></tr>')
    finalists=[s for s in swaps if s["stage"]=="final"]
    final_html="".join(f'<li>{escape(s["incoming"])} gegen {escape(s["outgoing"])} · '
                       f'Drawn {s["drawn_wr"]:.1f}% ({s["drawn_n"]}) · '
                       f'gepaarte Deck-Differenz {s["paired_delta_pp"]:+.1f} pp (N={s["paired_n"]})</li>'
                       for s in finalists)
    r=remora["current"]
    html="""<!doctype html><html lang="de"><head><meta charset="utf-8"><title>Sarkhan B3 Testboard</title>
<style>html{text-size-adjust:none;-webkit-text-size-adjust:none}body{font:15px system-ui;margin:2rem;color:#202124}
table{border-collapse:collapse}th,td{padding:.5rem;border-bottom:1px solid #bbb;text-align:left;white-space:nowrap}
th,button{cursor:pointer}small{display:block;color:#444;font-size:11px}</style></head><body>
<h1>Sarkhan B3 – Testboard</h1>"""
    html+=f'<p>{summary["attempts"]} ausgewertete Versuche · {escape(str(dict(outcomes)))}. Die Hauptliste bleibt unverändert.</p>'
    html+='<p>Drawn ist die primäre Kennzahl. Die Stichproben teilen Seeds und sind korreliert. Die Rangfolge dient der Exploration.</p>'
    html+='<p><a href="cards.csv">Karten CSV</a> · <a href="swaps.csv">Swap-Ergebnisse</a> · <a href="summary.json">Laufdaten</a></p>'
    html+='<h2>Finalisten</h2><ul>'+final_html+'</ul>'
    html+=f'<h2>Mystic Remora</h2><p>T1 gewirkt in {r["t1"]["n"]} gültigen Partien, davon mit mindestens einem Zug {r["t1"]["with_draw"]}. Später gewirkt in {r["later"]["n"]}, davon mit Zug {r["later"]["with_draw"]}. Beide Pilotvarianten liefen separat mit N300.</p>'
    html+='<h2>Alle Karten</h2><label>Suche <input id="search"></label><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(body)+'</tbody></table>'
    html+="""<script>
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
        metrics={m.title():{k:r[m+"_"+k] for k in ("n","wins","wr","lo","hi")} for m in METRICS}
        inspect[r["card"]]={"brackets":{"B3":dict(metrics=metrics,rank_sum=r["rank_sum"],
            ranks={m:r[m+"_rank"] for m in ("drawn","played","t4")},
            extra=r["origin"]+" · "+r["category"])}}
    (dest/"report.html").write_text(attach(html,inspect),encoding="utf8")
    print(json.dumps(dict(attempts=summary["attempts"],outcomes=outcomes,finalists=finalists),
                     indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
