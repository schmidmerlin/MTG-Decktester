"""Prepare standard public tables from a completed draw-target run."""
import csv
import gzip
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path


def wilson(w,n):
    if not n: return "",""
    z=1.959963984540054
    p=w/n
    c=(p+z*z/(2*n))/(1+z*z/n)
    d=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0,100*(c-d)),min(100,100*(c+d))


def prepare(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    spec=json.loads((src/"manifest.json").read_text())
    rows=list(csv.DictReader((src/"cards.csv").open()))
    allcounts={r["card"]:Counter() for r in rows}
    main=set(spec["main"])
    for path in sorted(src.glob("candidate-*.jsonl.gz")):
        card=spec["candidates"][int(path.name.split("-")[1].split(".")[0])]
        with gzip.open(path,"rt") as f:
            for line in f:
                g=json.loads(line)
                for n in (main-{g["cut"]})|{card,"Gandalf, Party Guest"}:
                    allcounts[n]["overall_n"]+=1
                    allcounts[n]["overall_wins"]+=g["outcome"]=="win"
    for r in rows:
        n=r["card"];r["bracket"]="B3";r["origin"]=r["role"];r["category"]=r["role"]
        for m in ("overall","drawn","played","t4","tutored"):
            if m=="overall":
                for k in ("n","wins"): r[m+"_"+k]=allcounts[n][m+"_"+k]
            elif m=="tutored":
                r[m+"_n"]=r[m+"_wins"]=0
            count,wins=int(r[m+"_n"]),int(r[m+"_wins"])
            r[m+"_wr"]=100*wins/count if count else ""
            r[m+"_lo"],r[m+"_hi"]=wilson(wins,count)
    for m in ("drawn","played","t4"):
        ordered=sorted((r for r in rows if int(r[m+"_n"])),key=lambda r:(-float(r[m+"_wr"]),r["card"]))
        rank={r["card"]:i+1 for i,r in enumerate(ordered)}
        for r in rows:r[m+"_rank"]=rank.get(r["card"],"")
    for r in rows:
        ranks=[r[m+"_rank"] for m in ("drawn","played","t4")]
        r["rank_sum"]=sum(ranks) if all(ranks) else ""
    fields=["card","bracket","origin","category","rank_sum"]
    for m in ("overall","drawn","played","t4","tutored"):
        fields += [m+"_"+k for k in ("n","wins","wr","lo","hi")]
    fields += [m+"_rank" for m in ("drawn","played","t4")]
    with (dst/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
    for n in ("report.html","baseline_cards.csv","manifest.json","summary.json"):
        shutil.copy2(src/n,dst/n)
    summary=json.loads((dst/"summary.json").read_text())
    summary["technical_limits"]=summary["outcomes"].get("limit",0)
    (dst/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    (dst/"selection.json").write_text(json.dumps({k:spec[k] for k in ("candidates","eligible","top20","lands","interaction","target_draws")},indent=2)+"\n")
    with (dst/"sources.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["card","source","drawn_n"])
        for r in rows:w.writerow([r["card"],"natural_or_fetch",r["drawn_n"]])
    with (dst/"composition.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["cut","games"]);w.writerows(summary["cuts"].items())
    page=(dst/"report.html").read_text().replace("Rank sum","Rank sum")
    page=page.replace("Conditional WR is not a causal swap effect.","Conditional WR is not a causal swap effect. Tutor metrics were not recorded. Rank sum uses candidate ranks.")
    (dst/"report.html").write_text(page)


if __name__=="__main__":prepare(Path(sys.argv[1]),Path(sys.argv[2]))
