"""Rebuild a standards-compliant report from verified replays and valid-draw extensions."""
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from .audit import HERE
from .stage_draw_randomswap import wilson
from .pool_review import data
from .rules import GANDALF, spell_type
from .land_pilot import MODAL_LANDS

METRICS=("overall","drawn","played","t4","tutored")


def read(path):
    with gzip.open(path,"rt") as f:
        yield from (json.loads(l) for l in f)


def write_csv(path,fields,rows):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)


def build(original,replay,extensions,dest):
    dest.mkdir(parents=True,exist_ok=False)
    spec=json.loads((original/"manifest.json").read_text())
    d=data()|json.loads((HERE/"throughput_oracle.json").read_text())
    main=set(spec["main"]); candidates=set(spec["candidates"])
    names=spec["main"]+[GANDALF]+spec["candidates"]
    def collect(games, baseline=False):
        counts={n:{m:[0,0] for m in METRICS} for n in names}
        sources=defaultdict(lambda:[0,0])
        outcomes=Counter();cuts=Counter(); validity=Counter()
        for g,card in games:
            outcomes[g["outcome"]]+=1
            if not baseline:cuts[g["cut"]]+=1
            if g["outcome"] not in ("win","loss","draw"):
                validity["excluded"]+=1
                continue
            win=g["outcome"]=="win"
            present=(main if baseline else (main-{g["cut"]})|{card})|{GANDALF}
            for n in present:
                counts[n]["overall"][0]+=1;counts[n]["overall"][1]+=win
            for m in ("drawn","played","t4"):
                for n in set(g[m])&present:
                    if n==GANDALF and m in ("drawn","t4"):continue
                    counts[n][m][0]+=1;counts[n][m][1]+=win
            for n,kinds in g["sources"].items():
                if n not in present:continue
                for kind,detail in kinds.items():
                    key=(n,kind,detail["source"])
                    sources[key][0]+=1;sources[key][1]+=win
                if "tutor" in kinds:
                    counts[n]["tutored"][0]+=1;counts[n]["tutored"][1]+=win
        return counts,sources,outcomes,cuts,validity

    def games():
        for i,card in enumerate(spec["candidates"]):
            for g in read(replay/f"candidate-{i:02d}.jsonl.gz"):yield g,card
        for g in read(extensions/"extensions.jsonl.gz"):yield g,g["candidate"]
    counts,sources,outcomes,cuts,validity=collect(games())
    bc,bs,bo,_,bv=collect(((g,None) for g in read(replay/"baseline.jsonl.gz")),True)
    assert all(counts[n]["drawn"][0]==300 for n in candidates)
    def table(c,baseline=False):
        ns=spec["main"]+[GANDALF] if baseline else names
        records=[]
        for n in ns:
            typ=spell_type(d[n]).split()
            if n==GANDALF:cat="Commander"
            elif "Land" in typ or n in MODAL_LANDS:cat="Land"
            elif n in set(spec["interaction"]):cat="Interaction/Protection"
            elif n in {"Sol Ring","Arcane Signet","Izzet Signet","Fellwar Stone","Relic of Legends",
                        "Talisman of Creativity","Talisman of Progress","Talisman of Conviction",
                        "Storm-Kiln Artist","Jeska's Will"}:cat="Mana/Ramp"
            elif "Creature" in typ:cat="Creature"
            else:cat="Utility"
            r=dict(card=n,bracket="B3",origin="Commander" if n==GANDALF else
                   "Main" if n in main else "Testboard",category=cat)
            for m in METRICS:
                num,w=c[n][m];wr=100*w/num if num else ""
                lo,hi=wilson(w,num)
                r.update({m+"_n":num,m+"_wins":w,m+"_wr":wr,m+"_lo":lo,m+"_hi":hi})
            records.append(r)
        for m in ("drawn","played","t4"):
            scores={r["card"]:Fraction(r[m+"_wins"],r[m+"_n"]) for r in records
                    if r[m+"_n"]>=20 and not (r["card"]==GANDALF and m!="played")}
            for r in records:
                n=r["card"];r[m+"_rank"]=1+sum(v>scores[n] for v in scores.values()) if n in scores else ""
        for r in records:
            ranks=[r[m+"_rank"] for m in ("drawn","played","t4")]
            r["rank_sum"]=sum(ranks) if all(ranks) else ""
        return sorted(records,key=lambda r:(r["drawn_rank"]== "",r["drawn_rank"] or 9999,r["card"]))
    rows=table(counts);base_rows=table(bc,True)
    fields=["card","bracket","origin","category","rank_sum"]
    for m in METRICS:fields += [m+"_"+k for k in ("n","wins","wr","lo","hi")]
    fields += [m+"_rank" for m in ("drawn","played","t4")]
    write_csv(dest/"cards.csv",fields,rows)
    write_csv(dest/"baseline_cards.csv",fields,base_rows)
    for filename,items in [("sources.csv",sources),("baseline_sources.csv",bs)]:
        data_rows=[dict(bracket="B3",card=n,origin=kind,source=source,n=v[0],wins=v[1],
                        wr=100*v[1]/v[0]) for (n,kind,source),v in sorted(items.items())]
        write_csv(dest/filename,["bracket","card","origin","source","n","wins","wr"],data_rows)
    write_csv(dest/"composition.csv",["bracket","metric","count","n","wr"],
              [dict(bracket="B3",metric="Cut: "+n,count=v,n=v,wr="") for n,v in cuts.most_common()])
    (dest/"selection.json").write_text(json.dumps({k:spec[k] for k in
        ("main","candidates","eligible","top20","lands","interaction","target_draws")},indent=2)+"\n")
    (dest/"run.json").write_text(json.dumps(spec,indent=2)+"\n")
    summary=dict(metric_schema="tutor-draw-separate-board-played-v2",
        report_title="Gandalf B3 · Random swaps (corrected)",
        description="One random protected cut per game. All 12 candidates reached 300 valid natural/fetch draws. "
        "Tutor access is separate. Limits are excluded from all rates. The independent baseline is separate.",
        outcomes={"B3":dict(outcomes)},technical_limits=validity["excluded"],
        baseline_outcomes=dict(bo),baseline_excluded=bv["excluded"],
        draw_definition="Natural and fetch access; fetch also counts as played. Tutor and selection tracked separately.",
        rank_definition="Competition ranks, minimum N=20; rank sum within this cohort.",
        limitations="Conditional rates do not identify causal swap effects. No new independent sample in replay.")
    (dest/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    import sys
    sys.path.insert(0,str(HERE.parents[1]/"tools"))
    from render_report_shell import render_run
    page=render_run(dest,"B3",summary["report_title"],summary["description"])
    page=page.replace("Drawn includes opening and natural extra draws.","Drawn includes opening, natural draws and fetches. Fetches also count as Played.")
    page=page.replace("T4 is natural access by turn 4.","T4 includes natural and fetch access by the end of the fourth own turn.")
    page=page.replace("Tutor access is separate.","Tutor access is separate.")
    page=page.replace("</body>","<p>Independent baseline: <a href=\"baseline_cards.csv\">card metrics</a> · <a href=\"baseline_sources.csv\">access sources</a>. "
        "Baseline outcomes: "+str(dict(bo))+". Selection, tutor and fetch sources can overlap per card.</p></body>")
    (dest/"report.html").write_text(page)
    return summary


if __name__=="__main__":
    build(*(Path(x) for x in sys.argv[1:5]))
