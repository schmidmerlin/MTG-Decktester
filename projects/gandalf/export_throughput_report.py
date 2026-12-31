"""Export standard report tables from the completed, compact game log."""
import csv
import gzip
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from .pool_review import data
from .audit import HERE
from math import sqrt

def wilson(w, n):
    p=w/n; z=1.96; d=1+z*z/n
    mid=(p+z*z/(2*n))/d
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return 100*(mid-half),100*(mid+half)
from .render_throughput_report import render


def export(root):
    root = Path(root)
    dest = root/"report"
    dest.mkdir(exist_ok=False)
    m = json.loads((root/"manifest.json").read_text())
    cards = data() | json.loads((HERE/"throughput_oracle.json").read_text())
    variants = m["variants"]
    base = set(m["baseline"])
    commander = "Gandalf, Party Guest"
    with (root/"cards.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    totals = {r["card"]: [0, 0] for r in rows}
    outcomes = Counter()
    with gzip.open(root/"games.jsonl.gz", "rt") as f:
        for line in f:
            g = json.loads(line)
            outcomes[g["outcome"]] += 1
            if g["outcome"] not in ("win","loss","draw"):
                continue
            v = variants[g["variant"]]
            for n in (base-set(v["removed"])) | set(v["added"]) | {commander}:
                totals[n][0] += 1
                totals[n][1] += g["outcome"] == "win"
    for r in rows:
        n = r["card"]
        r["origin"] = "commander" if n == commander else "main" if n in base else "candidate"
        r["bracket"] = "B3"
        r["category"] = cards[n]["type_line"]
        r["overall_n"], r["overall_wins"] = totals[n]
        r["tutored_n"], r["tutored_wins"] = 0, 0
        for metric in ("overall","drawn","played","t4","tutored"):
            num, win = int(r[metric+"_n"]), int(r[metric+"_wins"])
            lo, hi = wilson(win, num) if num else ("", "")
            r[metric+"_wr"] = 100*win/num if num else ""
            r[metric+"_lo"], r[metric+"_hi"] = lo, hi
    for metric in ("drawn","played","t4"):
        rates = sorted({float(r[metric+"_wr"]) for r in rows if int(r[metric+"_n"]) and r["origin"] != "commander"}, reverse=True)
        ranks = {v:i+1 for i,v in enumerate(rates)}
        for r in rows:
            r[metric+"_rank"] = ranks.get(float(r[metric+"_wr"]), "") if r[metric+"_wr"] != "" and r["origin"] != "commander" else ""
    for r in rows:
        ranks = [r[k+"_rank"] for k in ("drawn","played","t4")]
        r["rank_sum"] = sum(map(int,ranks)) if all(ranks) else ""
    with (dest/"cards.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (dest/"sources.csv").write_text("bracket,card,origin,source,n,wr\n")
    (dest/"composition.csv").write_text("bracket,metric,count,n,wr\n")
    (dest/"selection.json").write_text(json.dumps(variants,indent=2))
    (dest/"summary.json").write_text(json.dumps(dict(outcomes=dict(outcomes),
       technical_limits=outcomes["limit"], tutor_access="not recorded",
       composition_breakdown="not computed"),indent=2))
    for n in ("regression.json","analysis.md","manifest.json"):
        shutil.copyfile(root/n,dest/n)
    render(dest)
    sys.path.insert(0,str(HERE.parents[1]/"tools"))
    from report_validation import validate_report
    print(validate_report(dest,[r["card"] for r in rows],bracket="B3"))


if __name__ == "__main__":
    export(sys.argv[1])
