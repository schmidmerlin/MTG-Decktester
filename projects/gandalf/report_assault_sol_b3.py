"""Build the public report from completed matched B3 games without simulating."""
import csv
import gzip
import html
import json
from collections import defaultdict, Counter
from pathlib import Path

from .audit import HERE
from .assault_pilot import AssaultPilot
from .test_assault_sol_b3 import interval, dump

ROOT = HERE / "results/v4-b3-assault-sol-ring-n300"

def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def build(root=ROOT):
    run=json.loads((root/"run.json").read_text())
    summary=json.loads((root/"summary.json").read_text())
    decks=run["lists"]
    arms={}
    for label in decks:
        with gzip.open(root/(label+".jsonl.gz"),"rt") as f:
            arms[label]=[json.loads(line) for line in f]
    pilot=AssaultPilot(seed=1)
    categories={n:d["type_line"] for n,d in pilot.data.items()}
    with (root/"cards.csv").open() as f: cards=list(csv.DictReader(f))
    valid={"win","loss","draw"}
    allgames=[g for rows in arms.values() for g in rows if g["outcome"] in valid]
    for r in cards:
        r.update(bracket="B3",category=categories.get(r["card"],"Unknown"))
        if r["card"]=="Gandalf, Party Guest":
            n=len(allgames); w=sum(g["outcome"]=="win" for g in allgames)
            wr,lo,hi=interval(n,w)
            r.update(overall_n=n,overall_wins=w,overall_wr=wr,overall_lo=lo,overall_hi=hi)
    write_csv(root/"cards.csv",cards)
    summary.update(bracket="B3",technical_limits=sum(g["outcome"]=="limit" for rows in arms.values() for g in rows),
        valid_games=len(allgames),commander_played="Not recorded by this runner; commander excluded from card observations.",
        tutor_scope="Access events marked tutor, including hand tutors; tutor costs and names may be incomplete in the pilot.",
        cohort="V4 B3 matched seven-arm cohort; diagnostic games excluded")
    dump(root/"summary.json",summary)
    dump(root/"selection.json",dict(bracket="B3",reference="confirmed_v4",decks=decks))
    composition=[dict(arm=k,card=c) for k,d in decks.items() for c in ["Gandalf, Party Guest"]+d]
    write_csv(root/"composition.csv",composition)
    sources=defaultdict(lambda:[0,0])
    variants=[]
    for label,rows in arms.items():
        good=[g for g in rows if g["outcome"] in valid]
        counts=Counter(g["outcome"] for g in rows)
        p=summary["paired"].get(label,{})
        variants.append(dict(arm=label,attempts=len(rows),wins=counts["win"],losses=counts["loss"],
            draws=counts["draw"],limits=counts["limit"],valid=len(good),
            wr=100*counts["win"]/len(good),paired_delta=p.get("delta_pp",""),
            paired_lo=p.get("lo_pp",""),paired_hi=p.get("hi_pp","")))
        for g in good:
            for src,card in {(e.get("source","unknown"),e["card"]) for e in g["tutor_events"]}:
                counts2=sources[(label,src,card)]; counts2[0]+=1; counts2[1]+=g["outcome"]=="win"
    write_csv(root/"arms.csv",variants)
    source_rows=[dict(arm=a,source=s,card=c,n=n,wins=w,wr=100*w/n)
        for (a,s,c),(n,w) in sorted(sources.items())]
    if not source_rows: source_rows=[dict(arm="",source="",card="",n=0,wins=0,wr="")]
    write_csv(root/"sources.csv",source_rows)
    # Seed-level access traces for investigating the previously low Mana Sculpt Played WR.
    traces=[dict(arm=a,seed=g["seed"],outcome=g["outcome"],
        drawn="Mana Sculpt" in g["drawn"],played="Mana Sculpt" in g["played"],
        tutored="Mana Sculpt" in g["tutored"])
        for a,rows in arms.items() if "Mana Sculpt" in decks[a] for g in rows
        if "Mana Sculpt" in g["drawn"] or "Mana Sculpt" in g["played"]]
    write_csv(root/"mana_sculpt_trace.csv",traces)
    esc=lambda x:html.escape(str(x))
    by={r["card"]:r for r in cards}
    def pct(x): return f"{float(x):.2f}%" if x not in ("",None) else "—"
    heads=["Card","Origin","Drawn WR","Drawn N","Played WR","Played N","T4 WR","T4 N","Tutor WR","Tutor N","Rank sum"]
    body=[]
    for r in cards:
        vals=[r["card"],r["origin"]]
        for k in ("drawn","played","t4","tutored"):
            vals.extend([pct(r[k+"_wr"]),r[k+"_n"]])
        vals.append(r["rank_sum"] or "—")
        if r["origin"]=="Commander":
            vals[4:6]=["—","—"]
        body.append("<tr>"+ "".join("<td>"+esc(v)+"</td>" for v in vals)+"</tr>")
    armrows=[]
    for a in variants:
        cut="—" if a["arm"]=="baseline" else run["cut_candidates"][int(a["arm"][-1])-1]
        inc="—" if a["arm"]=="baseline" else ("Relentless Assault" if a["arm"].startswith("assault") else "Sol Ring")
        delta="—" if a["paired_delta"]=="" else f'{a["paired_delta"]:+.2f} pp'
        ci="—" if a["paired_lo"]=="" else f'{a["paired_lo"]:+.2f} to {a["paired_hi"]:+.2f}'
        armrows.append("<tr>"+"".join("<td>"+esc(v)+"</td>" for v in
            [inc,cut,a["wins"],a["losses"],a["limits"],pct(a["wr"]),delta,ci])+"</tr>")
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf B3 · Assault and Sol Ring</title>
<style>body{font:16px system-ui;margin:24px;color:#222}table{border-collapse:collapse}td,th{padding:6px 10px;border:1px solid #ddd;white-space:nowrap}th{background:#dce9f4;cursor:pointer}tr:nth-child(even){background:#f6f6f6}.scroll{overflow:auto}input{padding:7px}</style>
<h1>Gandalf V4 · B3 · Relentless Assault and Sol Ring</h1>
<p>Seven matched arms, 300 attempts each. The 12 diagnostic games are excluded from statistics. Limits are excluded from win rates. Paired intervals use jointly valid seeds.</p>
<h2>Deck results</h2><div class="scroll"><table><thead><tr>'''
    page+="".join("<th>"+h+"</th>" for h in ["IN","OUT","Wins","Losses","Limits","Valid WR","Paired delta","95% interval pp"])
    page+="</tr></thead><tbody>"+"".join(armrows)+"</tbody></table></div>"
    page+='''<h2>All cards · pooled compatible variants</h2>
<p>Drawn is the primary signal. Card rates are conditional observations and do not establish swap effects. Tutor access is separate. Commander Drawn and T4 are excluded. Commander Played was not recorded.</p>
<p><a href="cards.csv">Cards</a> · <a href="arms.csv">Arms</a> · <a href="sources.csv">Tutor sources</a> · <a href="composition.csv">Decks</a> · <a href="run.json">Run</a> · <a href="summary.json">Summary</a> · <a href="analysis.md">Analysis</a></p>
<input id="filter" placeholder="Find card"><div class="scroll"><table id="cards"><thead><tr>'''
    page+="".join("<th>"+h+"</th>" for h in heads)+"</tr></thead><tbody>"+"".join(body)+"</tbody></table></div>"
    page+='''<script>
const t=document.querySelector("#cards"), b=t.tBodies[0];
document.querySelector("#filter").oninput=e=>[...b.rows].forEach(r=>r.hidden=!r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()));
[...t.tHead.rows[0].cells].forEach((h,i)=>h.onclick=()=>{let d=h.dataset.dir==="1"?-1:1;h.dataset.dir=d;[...b.rows].sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;if(x==="—")return 1;if(y==="—")return -1;return d*(i<2?x.localeCompare(y):parseFloat(x)-parseFloat(y))}).forEach(r=>b.append(r))});
</script></html>'''
    (root/"report.html").write_text(page)
    return cards, variants, traces

if __name__=="__main__":
    build()
