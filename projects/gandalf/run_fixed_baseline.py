"""Fixed Gandalf B3 baseline after four approved swaps."""
import argparse
import csv
import gzip
import hashlib
import html
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from .audit import HERE, ROOT
from .pool_review import zones, legal_deck
from .run_pool import observations
from .throughput_loop_policy import LoopSafePilot
from . import run_b3

SWAPS = {
    "Glamdring, Foe-hammer": "Third Path Iconoclast",
    "World at War": "Savage Beating",
    "Expressive Iteration": "Frantic Search",
    "Unexpected Windfall": "Jeska's Will",
}


def reference():
    spec = json.loads((HERE / "fixed_swap_reference.json").read_text())
    old = spec["main"]
    assert len(old) == 99 and set(SWAPS) <= set(old)
    assert not set(SWAPS.values()) & set(old)
    main = [SWAPS.get(n, n) for n in old]
    assert legal_deck(main)
    return main


def batch(args):
    start, end, seed, main = args
    z = dict(zones(), Maindeck=main)
    names = set(main) | set(z["Commander"])
    rows = []
    with patch.object(run_b3, "deck", return_value=z):
        for i in range(start, end):
            g = run_b3.game(seed + i, i % 4, LoopSafePilot)
            seen = observations(g, names)
            rows.append(dict(seed=seed+i, seat=i%4, outcome=g["outcome"],
                             round=g["round"], **{k: sorted(v) for k,v in seen.items()}))
    return rows


def report(out, rows, main):
    from math import sqrt
    valid = [r for r in rows if r["outcome"] in ("win", "loss", "draw")]
    outcomes = Counter(r["outcome"] for r in rows)
    fields = ["card"]
    for k in ("drawn", "played", "t4"):
        fields += [k+"_n", k+"_wins", k+"_wr", k+"_lo", k+"_hi"]
    records = []
    for n in ["Gandalf, Party Guest"] + main:
        row = {"card": n}
        for k in ("drawn", "played", "t4"):
            games = [r for r in valid if n in r[k]]
            count = len(games)
            wins = sum(r["outcome"] == "win" for r in games)
            row[k+"_n"], row[k+"_wins"] = count, wins
            if count:
                p = wins/count
                z = 1.96
                den = 1+z*z/count
                center = (p+z*z/(2*count))/den
                radius = z*sqrt(p*(1-p)/count+z*z/(4*count*count))/den
                row.update({k+"_wr":100*p, k+"_lo":100*(center-radius), k+"_hi":100*(center+radius)})
            else:
                row.update({k+"_wr":"", k+"_lo":"", k+"_hi":""})
        records.append(row)
    with (out/"cards.csv").open("w", newline="") as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(records)
    summary = dict(games=len(rows), valid=len(valid), outcomes=outcomes,
                   win_ratio=100*outcomes["win"]/len(valid) if valid else None,
                   swaps=SWAPS, main=main, commander="Gandalf, Party Guest",
                   metrics="Drawn = retained opening/natural/fetch; Played = cast/land; T4 = own turn <= 4. Limits excluded, draws included.")
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    heads=["Card","Drawn WR","N","Played WR","N","T4 WR","N"]
    body=[]
    for r in records:
        cells=[html.escape(r["card"])]
        for k in ("drawn","played","t4"):
            cells += [f'{r[k+"_wr"]:.2f}%' if r[k+"_wr"] != "" else "—", str(r[k+"_n"])]
        body.append("<tr>"+"".join("<td>"+c+"</td>" for c in cells)+"</tr>")
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Gandalf B3 baseline N1000</title>
<style>html{-webkit-text-size-adjust:none;text-size-adjust:none}body{font:16px system-ui;margin:24px}table{border-collapse:collapse}th,td{padding:7px 12px;border:1px solid #ddd}th{cursor:pointer;background:#ddd}tr:nth-child(even){background:#f5f5f5}</style>
<h1>Gandalf B3 · N1000 fixed baseline</h1>'''
    page+=f'<p>{len(rows)} games · {outcomes["win"]} wins · {outcomes["loss"]} losses · {outcomes["draw"]} draws · {outcomes["limit"]} limits. Valid WR {summary["win_ratio"]:.2f}%.</p>'
    page+='<p>Fixed deck, no swaps during games. Limits excluded. <a href="cards.csv">CSV with 95% intervals</a> · <a href="summary.json">Deck and summary</a></p><table><thead><tr>'
    page+="".join("<th>"+h+"</th>" for h in heads)+"</tr></thead><tbody>"+"".join(body)+"</tbody></table>"
    page+='''<script>document.querySelectorAll("th").forEach((h,i)=>h.onclick=()=>{let b=document.querySelector("tbody"),d=h.dataset.d==="1"?-1:1;h.dataset.d=d;[...b.rows].sort((a,c)=>d*(i?parseFloat(a.cells[i].textContent)-parseFloat(c.cells[i].textContent):a.cells[i].textContent.localeCompare(c.cells[i].textContent))).forEach(r=>b.append(r))});</script></html>'''
    (out/"report.html").write_text(page)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--execute",action="store_true")
    p.add_argument("--workers",type=int,default=6)
    p.add_argument("--seed",type=int,default=25100000)
    a=p.parse_args()
    main=reference()
    if not a.execute:
        print(json.dumps(dict(main=main,swaps=SWAPS),indent=2)); return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,main+["Gandalf, Party Guest"],[
        "projects/gandalf/pilot_validation.json","projects/gandalf/pool_validation.json",
        "projects/gandalf/fixed_baseline_validation.json"])
    if not gate["ready"]: raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    files=sorted(HERE.glob("*.py"))+[HERE/"fixed_swap_reference.json",HERE/"throughput_oracle.json",HERE/"oracle.json"]
    manifest=dict(games=1000,seed_start=a.seed,seat="i % 4",pilot="LoopSafePilot",
                  swaps=SWAPS,main=main,source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
    (a.out/"run.json").write_text(json.dumps(manifest,indent=2)+"\n")
    jobs=[(i,min(i+25,1000),a.seed,main) for i in range(0,1000,25)]
    rows=[]
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        for result in pool.map(batch,jobs):
            rows.extend(result)
            print(f"{len(rows)}/1000",flush=True)
    with gzip.open(a.out/"games.jsonl.gz","wt") as f:
        for row in rows: f.write(json.dumps(row,separators=(",",":"))+"\n")
    report(a.out,rows,main)
    (HERE/"deck_fixed_baseline.txt").write_text("[Commander]\n1 Gandalf, Party Guest\n\n[Maindeck]\n"+"".join("1 "+n+"\n" for n in main)+"\n[Testboard]\n\n[Excluded]\n")
    print((a.out/"summary.json").read_text()[:400],flush=True)


if __name__=="__main__": main()
