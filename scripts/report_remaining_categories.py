"""Report each remaining B4 category and every matched swap."""
import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects/aragorn/tests"))
from run_remaining_categories import adapter


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    run = p.parse_args().run.resolve()
    cfg = json.loads((run / "run.json").read_text())
    assert cfg["status"] == "finished"
    variants = json.loads((run / "selection.json").read_text())
    results = {r["id"]: r for r in cfg["results"]}
    assert len(results) == len(variants)
    metadata = adapter.base.gc.metadata.cards
    names = [n for c in cfg["categories"] for n in c["incoming"]]
    (run / "report_pool.json").write_text(json.dumps(dict(cards=[
        dict(name=n, metadata=metadata[n]) for n in names]), ensure_ascii=False), encoding="utf8")
    report = run / "report"
    subprocess.run([sys.executable, str(ROOT / "projects/aragorn/tests/report_randomswap.py"),
                    str(run), str(report), "--pool", str(run / "report_pool.json")], cwd=ROOT, check=True)
    shutil.copy2(run / "run.json", report / "run.json")
    subprocess.run([sys.executable, str(ROOT / "tools/render_report_shell.py"), "--run", str(report),
                    "--bracket", "B4", "--title", "Aragorn B4 · Remaining categories",
                    "--description", "Individual matched swaps across six functional categories.",
                    "--out", str(report / "report.html")], cwd=ROOT, check=True)
    rows = []
    for v in variants:
        s = results[v["id"]]["paired"]
        rows.append(dict(category=v["category"], incoming=v["incoming"], outgoing=v["outgoing"],
                         lands=v["lands"], gc=v["gc"], n=s.get("n", 0),
                         swap_wr=s.get("candidate_wr"), baseline_wr=s.get("reference_wr"),
                         delta_pp=s.get("delta_pp"), lo=s.get("lo"), hi=s.get("hi"),
                         excluded=s.get("excluded", 0), swap_only=s.get("candidate_only", 0),
                         baseline_only=s.get("reference_only", 0)))
    rows.sort(key=lambda r: (r["category"], -(r["delta_pp"] or 0)))
    write_csv(report / "category_pairs.csv", rows)
    (report / "category_pairs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    best = [max((r for r in rows if r["category"] == c["category"]), key=lambda r: r["delta_pp"])
            for c in cfg["categories"]]
    write_csv(report / "category_best.csv", best)
    def fmt(x):
        return "—" if x is None else f"{x:.1f}"
    def table(data):
        heads = ["Category", "Incoming", "Outgoing", "N", "WR %", "Base %", "Δ pp", "95% interval"]
        return ("<table><thead><tr>"+"".join("<th>"+html.escape(h)+"</th>" for h in heads)
                +"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>"
                for x in [r["category"], r["incoming"], r["outgoing"], r["n"], fmt(r["swap_wr"]),
                          fmt(r["baseline_wr"]), fmt(r["delta_pp"]), f'[{fmt(r["lo"])}, {fmt(r["hi"])}]'])
                +"</tr>" for r in data)+"</tbody></table>")
    section = ("<section><h2>Best observed swap per category</h2><p>Exploratory maxima across many "
               "comparisons. Approximate paired 95% intervals are unadjusted for selection. "
               "Technical limits are excluded.</p>"+table(best)+
               '<p><a href="category_pairs.csv">All comparisons CSV</a> · '
               '<a href="category_pairs.json">All comparisons JSON</a></p>'
               "<details><summary>All individual swaps</summary>"+table(rows)+"</details></section>")
    page = (report / "report.html").read_text()
    page = re.sub(r"(<body[^>]*>)", lambda m: m.group(1)+section, page, count=1, flags=re.I)
    (report / "report.html").write_text(page)
    print("Report:", report)


if __name__ == "__main__":
    main()
