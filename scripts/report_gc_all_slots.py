"""Build the public GC slot report from a completed compact simulation archive."""
import argparse
import csv
import gzip
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "projects/aragorn/tests"))
from run_gc_all_slots import paired, VALID


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    a = ap.parse_args()
    run = a.run.resolve()
    config = json.loads((run / "run.json").read_text())
    assert config["status"] == "finished"
    selection = json.loads((run / "selection.json").read_text())
    results = {r["id"]: r for r in config["results"]}
    assert len(results) == len(selection)
    gc = json.loads((ROOT / "projects/aragorn/gc_pool.json").read_text())
    cards = {c["name"]: c for c in gc["cards"]}
    cards["Spire Garden"] = json.loads((ROOT / "baseline_v06/engine/cards.json").read_text())["Spire Garden"]
    pool = dict(cards=[dict(name=n, metadata=cards[n]) for n in [*config["incoming"], "Spire Garden"]])
    (run / "report_pool.json").write_text(json.dumps(pool), encoding="utf8")
    report = run / "report"
    subprocess.run([sys.executable, str(ROOT / "projects/aragorn/tests/report_randomswap.py"),
                    str(run), str(report), "--pool", str(run / "report_pool.json")], cwd=ROOT, check=True)
    for name in ("run.json",):
        shutil.copy2(run / name, report / name)
    subprocess.run([sys.executable, str(ROOT / "tools/render_report_shell.py"), "--run", str(report),
                    "--bracket", "B4", "--title", "Aragorn B4 · All GC slots",
                    "--description", "Exhaustive Game Changer replacements with matched seeds and Gemstone diagnostics.",
                    "--out", str(report / "report.html")], cwd=ROOT, check=True)
    rows = []
    for v in selection:
        r = results[v["id"]]
        p = r["paired"]
        rows.append(dict(incoming=v["incoming"], outgoing=v["outgoing"], kind=v["kind"],
                         removed=" | ".join(v["removed"]), added=" | ".join(v["added"]),
                         lands=v["lands"], gc=v["gc"], fast_mana=v["fast_mana"],
                         n=p.get("n", 0), swap_wr=p.get("candidate_wr"),
                         baseline_wr=p.get("reference_wr"), delta_pp=p.get("delta_pp"),
                         lo=p.get("lo"), hi=p.get("hi"), excluded=p.get("excluded", 0),
                         swap_only=p.get("candidate_only", 0), baseline_only=p.get("reference_only", 0)))
    rows.sort(key=lambda r: (r["delta_pp"] is not None, r["delta_pp"] or 0), reverse=True)
    write_csv(report / "gc_pairs.csv", rows)
    (report / "gc_pairs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    diagnostic = []
    by_id = {v["id"]: v for v in selection}
    ids = {v["id"] for v in selection if v["incoming"] in ("Chrome Mox", "Jeska's Will")
           and v["kind"] in ("gemstone_compensated", "gemstone_only")}
    outcomes = {i: {} for i in ids}
    with gzip.open(run / "games.jsonl.gz", "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            if r["variant"] in outcomes:
                outcomes[r["variant"]][r["seed"]] = r["outcome"]
    for new in ("Chrome Mox", "Jeska's Will"):
        comp = next(i for i in ids if by_id[i]["incoming"] == new and by_id[i]["kind"] == "gemstone_compensated")
        solo = next(i for i in ids if by_id[i]["incoming"] == new and by_id[i]["kind"] == "gemstone_only")
        p = paired((outcomes[comp][s], outcomes[solo][s]) for s in outcomes[comp])
        diagnostic.append(dict(incoming=new, comparison="compensated minus Gemstone only", **p))
    # Preserve all keys even if some pairs were excluded.
    keys = list(dict.fromkeys(k for r in diagnostic for k in r))
    with (report / "gemstone_diagnostics.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(diagnostic)
    (report / "gemstone_diagnostics.json").write_text(json.dumps(diagnostic, ensure_ascii=False, indent=2))
    def fmt(x):
        return "—" if x is None else f"{x:.1f}"
    def table(head, data):
        return "<table><thead><tr>" + "".join("<th>"+html.escape(h)+"</th>" for h in head) + \
            "</tr></thead><tbody>" + "".join("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>" for x in row)+
                                            "</tr>" for row in data) + "</tbody></table>"
    section = """<section style="padding:1rem;overflow:auto"><h2>GC slot comparisons</h2>
    <p>Each row compares the same seeds to the unchanged deck. Gemstone compensation replaces Arcane Signet with Spire Garden (36 lands). Cradle replacements have 35 lands. The two Gemstone-only diagnostics also have 35 lands. Intervals are approximate paired 95% intervals, unadjusted for multiple comparisons.</p>
    <p><a href="gc_pairs.csv">All comparisons CSV</a> · <a href="gc_pairs.json">JSON</a> · <a href="gemstone_diagnostics.csv">Gemstone diagnostics CSV</a></p>"""
    section += table(["Incoming", "Outgoing", "Mode", "Lands", "N", "WR %", "Base %", "Δ pp", "95% interval"],
                     [[r["incoming"], r["outgoing"], r["kind"], r["lands"], r["n"], fmt(r["swap_wr"]),
                       fmt(r["baseline_wr"]), fmt(r["delta_pp"]), f'[{fmt(r["lo"])}, {fmt(r["hi"])}]'] for r in rows])
    section += "<h3>Gemstone compensation effect</h3><p>Compensated minus Gemstone-only, using matched seeds.</p>"
    section += table(["Incoming", "N", "Δ pp", "95% interval"],
                     [[r["incoming"], r.get("n", 0), fmt(r["delta_pp"]), f'[{fmt(r["lo"])}, {fmt(r["hi"])}]']
                      for r in diagnostic]) + "</section>"
    page = (report / "report.html").read_text()
    page = re.sub(r"(<body[^>]*>)", lambda m: m.group(1)+section, page, count=1, flags=re.I)
    (report / "report.html").write_text(page)
    print("Report:", report)


if __name__ == "__main__":
    main()
