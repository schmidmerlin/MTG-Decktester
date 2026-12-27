"""Render the full matched interaction slot screen."""
import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    run = p.parse_args().run.resolve()
    cfg = json.loads((run / "run.json").read_text())
    assert cfg["status"] == "finished"
    variants = json.loads((run / "selection.json").read_text())
    results = {r["id"]: r for r in cfg["results"]}
    assert len(results) == len(variants)
    sys.path.insert(0, str(ROOT / "baseline_v06/engine"))
    import common as metadata
    sys.path.insert(0, str(ROOT / "projects/aragorn/tests"))
    import testboard_cards  # registers legacy metadata
    cards = metadata.cards
    pool = dict(cards=[dict(name=n, metadata=cards[n]) for n in cfg["incoming"]])
    (run / "report_pool.json").write_text(json.dumps(pool), encoding="utf8")
    report = run / "report"
    subprocess.run([sys.executable, str(ROOT / "projects/aragorn/tests/report_randomswap.py"),
                    str(run), str(report), "--pool", str(run / "report_pool.json")], cwd=ROOT, check=True)
    shutil.copy2(run / "run.json", report / "run.json")
    subprocess.run([sys.executable, str(ROOT / "tools/render_report_shell.py"), "--run", str(report),
                    "--bracket", "B4", "--title", "Aragorn B4 · Noncreature interaction",
                    "--description", "Matched single swaps across all noncreature protection and interaction slots.",
                    "--out", str(report / "report.html")], cwd=ROOT, check=True)
    rows = []
    for v in variants:
        s = results[v["id"]]["paired"]
        rows.append(dict(incoming=v["incoming"], outgoing=v["outgoing"], lands=v["lands"], gc=v["gc"],
                         n=s.get("n", 0), swap_wr=s.get("candidate_wr"), baseline_wr=s.get("reference_wr"),
                         delta_pp=s.get("delta_pp"), lo=s.get("lo"), hi=s.get("hi"),
                         excluded=s.get("excluded", 0), swap_only=s.get("candidate_only", 0),
                         baseline_only=s.get("reference_only", 0)))
    rows.sort(key=lambda r: (r["delta_pp"] is not None, r["delta_pp"] or 0), reverse=True)
    with (report / "interaction_pairs.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (report / "interaction_pairs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    def fmt(x):
        return "—" if x is None else f"{x:.1f}"
    def table(data):
        heads = ["Incoming", "Outgoing", "Lands", "GC", "N", "WR %", "Base %", "Δ pp", "95% interval"]
        return ("<table><thead><tr>"+"".join("<th>"+html.escape(h)+"</th>" for h in heads)
                +"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>"
                for x in [r["incoming"], r["outgoing"], r["lands"], r["gc"], r["n"], fmt(r["swap_wr"]),
                          fmt(r["baseline_wr"]), fmt(r["delta_pp"]), f'[{fmt(r["lo"])}, {fmt(r["hi"])}]'])
                +"</tr>" for r in data)+"</tbody></table>")
    section = ("<section><h2>Interaction slot comparisons</h2><p>Each incoming card replaces each of the "
               "nine designated slots individually. The unchanged deck shares the seed schedule. "
               "Replacing a mainboard Game Changer reduces the GC count. Intervals are approximate "
               "paired 95% intervals without adjustment for multiple comparisons.</p>"
               '<p><a href="interaction_pairs.csv">All pairs CSV</a> · '
               '<a href="interaction_pairs.json">All pairs JSON</a></p>'+table(rows)+"</section>")
    page = (report / "report.html").read_text()
    page = re.sub(r"(<body[^>]*>)", lambda m: m.group(1)+section, page, count=1, flags=re.I)
    (report / "report.html").write_text(page)
    print("Report:", report)


if __name__ == "__main__":
    main()
