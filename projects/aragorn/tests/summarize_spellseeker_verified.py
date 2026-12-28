"""Build the paired comparison and compact outcome archive for a verified run."""
import csv
import gzip
import html
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

def main(path):
    p=Path(path)
    read=lambda f:json.loads(f.read_text(encoding="utf8"))
    mapping={v["id"]:v["paired_block"] for v in read(p/"plus_land/selection.json")}
    free={}; counts=defaultdict(Counter)
    with gzip.open(p/"outcomes.csv.gz","wt",newline="",encoding="utf8") as archive:
        w=csv.writer(archive);w.writerow(["arm","block","seed","outcome","route"])
        for arm,file in (("free",p/"games.jsonl.gz"),("plus_land",p/"plus_land/games.jsonl.gz")):
            with gzip.open(file,"rt",encoding="utf8") as f:
                for line in f:
                    r=json.loads(line);b=r["variant"] if arm=="free" else mapping[r["variant"]]
                    counts[arm][r["outcome"]]+=1
                    w.writerow([arm,b,r["seed"],r["outcome"],r.get("route","")])
                    if arm=="free":free[b,r["seed"]]=r["outcome"]
                    else:
                        y=free[b,r["seed"]];x=r["outcome"]
                        if x in ("win","loss","draw") and y in ("win","loss","draw"):
                            differences[b].append(int(x=="win")-int(y=="win"))
    n=sum(map(len,differences.values()))
    d=sum(map(sum,differences.values()))/n
    k=len(differences)
    se=math.sqrt(k/(k-1)*sum((sum(v)-d*len(v))**2 for v in differences.values()))/n
    result=dict(outcomes=counts,valid_pairs=n,blocks=k,delta_pp=100*d,
                lo_pp=100*(d-1.96*se),hi_pp=100*(d+1.96*se),
                method="Paired game outcomes, standard error clustered by adaptive deck block. Approximate interval.")
    (p/"comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    esc=html.escape
    rows=""
    for arm in ("free","plus_land"):
        c=counts[arm];valid=c["win"]+c["loss"]+c["draw"]
        rows+=f"<tr><td>{arm}</td><td>{c['win']}</td><td>{valid}</td><td>{100*c['win']/valid:.2f}%</td><td>{c['limit']}</td></tr>"
    page=f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Aragorn B4 · Verified exploration</title>
<style>html{{-webkit-text-size-adjust:none}}body{{font:16px system-ui;margin:24px;color:#193044}}table{{border-collapse:collapse}}td,th{{border:1px solid #bbb;padding:8px}}a{{color:#145480}}</style>
<h1>Aragorn B4 · Spellseeker exploration</h1>
<p><a href="report_free/report.html">Full sortable free-swap report</a> · <a href="report_plus_land/report.html">Full sortable +land report</a></p>
<table><tr><th>Arm</th><th>Wins</th><th>Valid games</th><th>WR</th><th>Technical limits</th></tr>{rows}</table>
<p>Paired +land minus free: {100*d:+.2f} pp, approximate 95% interval [{100*(d-1.96*se):+.2f}, {100*(d+1.96*se):+.2f}] pp, {n} valid pairs. Clustered by deck block.</p>
<p>Reference: Jeska’s Will for Aura Shards, Spellseeker for Heronblade Elite. Free swaps can exchange lands and nonlands. The second arm exchanges one additional random nonland for a land. No unchanged-reference games were run.</p>
<p>All 17 candidates met 100 Drawn / 40 T4 in the free arm. Four fall below one or both targets in the paired land arm. Conditional card rates describe overlapping multi-swaps and do not measure individual swap effects.</p>
<p><a href="comparison.json">Paired statistics</a> · <a href="report_validation.json">Report validation</a></p></html>"""
    (p/"report.html").write_text(page,encoding="utf8")

differences=defaultdict(list)
if __name__=="__main__":main(sys.argv[1])
