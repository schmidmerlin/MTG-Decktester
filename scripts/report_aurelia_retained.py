"""Render a fresh retained-pool exploration and its cutoff provenance."""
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
sys.path.insert(0, str(ROOT / "projects/aragorn/tests"))
from run_aurelia_retained import adapter


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    run = p.parse_args().run.resolve()
    cfg = json.loads((run / "run.json").read_text())
    assert cfg["status"] in ("finished", "incomplete")
    metadata = adapter.base.gc.metadata.cards
    (run / "report_pool.json").write_text(json.dumps(dict(cards=[
        dict(name=n, metadata=metadata[n]) for n in cfg["pool"]]), ensure_ascii=False), encoding="utf8")
    report = run / "report"
    subprocess.run([sys.executable, str(ROOT / "projects/aragorn/tests/report_randomswap.py"),
                    str(run), str(report), "--pool", str(run / "report_pool.json")], cwd=ROOT, check=True)
    shutil.copy2(run / "run.json", report / "run.json")
    shutil.copy2(ROOT / "projects/aragorn/reviews/b4_aurelia_draw_cutoff_2026-12-28.json",
                 report / "cutoff_review.json")
    subprocess.run([sys.executable, str(ROOT / "tools/render_report_shell.py"), "--run", str(report),
                    "--bracket", "B4", "--title", "Aragorn B4 · Aurelia retained pool",
                    "--description", "Fresh category-matched random swaps after the Aurelia Draw WR cutoff.",
                    "--out", str(report / "report.html")], cwd=ROOT, check=True)
    with (report / "cards.csv").open(encoding="utf8") as f:
        cards = {r["card"]: r for r in csv.DictReader(f)}
    rows = []
    for n in cfg["pool"]:
        r = cards[n]
        rows.append(dict(card=n, drawn_n=int(r["drawn_n"]), drawn_wr=float(r["drawn_wr"]) if r["drawn_wr"] else None,
                         played_n=int(r["played_n"]), played_wr=float(r["played_wr"]) if r["played_wr"] else None,
                         t4_n=int(r["t4_n"]), t4_wr=float(r["t4_wr"]) if r["t4_wr"] else None,
                         overall_wr=float(r["overall_wr"]) if r["overall_wr"] else None))
    rows.sort(key=lambda r: r["drawn_wr"] or 0, reverse=True)
    with (report / "retained_results.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    def fmt(x):
        return "—" if x is None else f"{x:.1f}"
    heads = ["Card", "Drawn N", "Draw WR %", "Played N", "Played WR %", "T4 N", "T4 WR %"]
    section = ("<section><h2>Retained candidates · fresh sample</h2>"
               "<p>Four category-matched swaps per variant. Rates describe access in multi-swap decks "
               "and do not isolate individual effects. The previous cohort is not pooled.</p>"
               '<p><a href="retained_results.csv">Retained results CSV</a> · '
               '<a href="cutoff_review.json">Cutoff decisions and sources</a></p><table><thead><tr>'
               +"".join("<th>"+html.escape(h)+"</th>" for h in heads)+"</tr></thead><tbody>"
               +"".join("<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in
                  [r["card"], r["drawn_n"], fmt(r["drawn_wr"]), r["played_n"], fmt(r["played_wr"]),
                   r["t4_n"], fmt(r["t4_wr"])])+"</tr>" for r in rows)+"</tbody></table></section>")
    page = (report / "report.html").read_text()
    page = re.sub(r"(<body[^>]*>)", lambda m: m.group(1)+section, page, count=1, flags=re.I)
    (report / "report.html").write_text(page)
    print("Report:", report)


if __name__ == "__main__":
    main()
