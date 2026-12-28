"""Render all nonland individual swaps and paired Jeska land diagnostics."""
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
from run_all_nonland_swaps import adapter, paired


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
    selection = json.loads((run / "selection.json").read_text())
    results = {r["id"]: r for r in cfg["results"]}
    assert len(results) == len(selection)
    names = [*cfg["incoming"], "Jeska's Will", "Spire Garden"]
    metadata = adapter.base.gc.metadata.cards
    (run / "report_pool.json").write_text(json.dumps(dict(cards=[
        dict(name=n, metadata=metadata[n]) for n in names]), ensure_ascii=False), encoding="utf8")
    merged = run / "games.jsonl.gz"
    if merged.exists():
        raise ValueError("Temporary merged archive already exists")
    try:
        with merged.open("xb") as dest:
            for path in sorted(run.glob("games-*.jsonl.gz")):
                with path.open("rb") as src:
                    shutil.copyfileobj(src, dest)
        report = run / "report"
        subprocess.run([sys.executable, str(ROOT / "projects/aragorn/tests/report_randomswap.py"),
                        str(run), str(report), "--pool", str(run / "report_pool.json")], cwd=ROOT, check=True)
    finally:
        if merged.exists():
            merged.unlink()
    shutil.copy2(run / "run.json", report / "run.json")
    subprocess.run([sys.executable, str(ROOT / "tools/render_report_shell.py"), "--run", str(report),
                    "--bracket", "B4", "--title", "Aragorn B4 · All nonland swaps",
                    "--description", "Individual swaps across every nonland slot and Jeska land diagnostics.",
                    "--out", str(report / "report.html")], cwd=ROOT, check=True)
    rows = []
    for v in selection:
        s = results[v["id"]]["paired"]
        rows.append(dict(incoming=v["incoming"], outgoing=v["outgoing"], mode=v["mode"], lands=v["lands"],
                         n=s.get("n", 0), swap_wr=s.get("candidate_wr"), baseline_wr=s.get("reference_wr"),
                         delta_pp=s.get("delta_pp"), lo=s.get("lo"), hi=s.get("hi"),
                         excluded=s.get("excluded", 0), swap_only=s.get("candidate_only", 0),
                         baseline_only=s.get("reference_only", 0)))
    rows.sort(key=lambda r: (r["delta_pp"] is not None, r["delta_pp"] or 0), reverse=True)
    write_csv(report / "all_pairs.csv", rows)
    (report / "all_pairs.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    best = [next(r for r in rows if r["incoming"] == n and r["mode"] == "individual")
            for n in cfg["incoming"]]
    best.sort(key=lambda r: r["delta_pp"], reverse=True)
    write_csv(report / "best_per_candidate.csv", best)
    ids = {v["id"]: v for v in selection if v["mode"].startswith("jeska_")}
    outcomes = {i: {} for i in ids}
    shard = run / f'games-{len(cfg["incoming"]):02d}.jsonl.gz'
    with gzip.open(shard, "rt", encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            outcomes[r["variant"]][r["seed"]] = r["outcome"]
    diag = []
    for old in cfg["gc_slots"]:
        a = next(i for i,v in ids.items() if v["outgoing"] == old and v["mode"] == "jeska_plus_land")
        b = next(i for i,v in ids.items() if v["outgoing"] == old and v["mode"] == "jeska_only")
        diag.append(dict(outgoing=old, comparison="plus land minus no second swap",
                         **paired((outcomes[a][s], outcomes[b][s]) for s in outcomes[a])))
    keys = list(dict.fromkeys(k for r in diag for k in r))
    with (report / "jeska_land_effect.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(diag)
    jeska = [r for r in rows if r["mode"].startswith("jeska_")]
    write_csv(report / "jeska_gc.csv", jeska)
    def fmt(x):
        return "—" if x is None else f"{x:.1f}"
    def table(data):
        heads = ["Incoming", "Outgoing", "Mode", "Lands", "N", "WR %", "Base %", "Δ pp", "95% interval"]
        return ("<table><thead><tr>"+"".join("<th>"+html.escape(h)+"</th>" for h in heads)
                +"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+html.escape(str(x))+"</td>"
                for x in [r["incoming"], r["outgoing"], r["mode"], r["lands"], r["n"], fmt(r["swap_wr"]),
                          fmt(r["baseline_wr"]), fmt(r["delta_pp"]), f'[{fmt(r["lo"])}, {fmt(r["hi"])}]'])
                +"</tr>" for r in data)+"</tbody></table>")
    section = ("<section><h2>Best individual swap per candidate</h2><p>Every retained card was tested "
               "against every nonland mainboard slot. Each comparison uses the unchanged deck and matched seeds. "
               "Best rows are selected from 63 comparisons per candidate. Intervals are approximate, "
               "unadjusted for multiple comparisons.</p>"
               '<p><a href="all_pairs.csv">All pairs CSV</a> · <a href="all_pairs.json">JSON</a> · '
               '<a href="best_per_candidate.csv">Best per candidate</a> · '
               '<a href="jeska_gc.csv">Jeska GC results</a> · '
               '<a href="jeska_land_effect.csv">Direct land effects</a></p>'
               +table(best)+"<h2>Jeska’s Will versus all GCs</h2><p>The second swap is Arcane Signet "
               "to Spire Garden. With nonland outgoing GCs this increases lands to 37.</p>"
               +table(jeska)+"</section>")
    page = (report / "report.html").read_text()
    page = re.sub(r"(<body[^>]*>)", lambda m: m.group(1)+section, page, count=1, flags=re.I)
    (report / "report.html").write_text(page)
    print("Report:", report)


if __name__ == "__main__":
    main()
