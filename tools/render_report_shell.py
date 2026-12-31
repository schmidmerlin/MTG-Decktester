"""Render the reusable single-bracket report shell from an existing result folder."""
import argparse
import csv
import html
import json
import re
from pathlib import Path

from card_inspect import attach

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/report_empty.html"
COLORS = {
    "Land": ("#E5E7EB", "#B8C0CC"),
    "Mana/Ramp": ("#D5EAD6", "#93C59A"),
    "Interaction/Protection": ("#E7DDF3", "#BA9FD5"),
    "Creature": ("#FFF1D6", "#E7C280"),
    "Utility": ("#DCE9F4", "#9BBFDF"),
    "Commander": ("#FFE3AC", "#E5BA63"),
}
HEADERS = ("Bracket", "Card", "Origin", "Category", "In-deck N", "In-deck WR",
           "Drawn N", "Drawn WR", "Played N", "Played WR", "T4 N", "T4 WR",
           "Rank sum", "Tutor Draw N", "Tutor Draw WR", "Coverage", "Assessment", "Status",
           "Recommendation", "In blocks", "Out blocks", "Out games", "Reason")


def fill_slot(page, name, content):
    pattern = rf"(<!-- BEGIN:{name} -->).*?(<!-- END:{name} -->)"
    page, count = re.subn(pattern, lambda m: m[1] + content + m[2], page, flags=re.S)
    if count != 1:
        raise ValueError(f"Expected one slot: {name}")
    return page


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def render_run(run, bracket, title=None, description=None):
    # Import here to share the inspector data format without a module cycle.
    from single_bracket_view import inspect_data, number

    run = Path(run)
    rows = [r for r in read_csv(run / "cards.csv") if r["bracket"] == bracket]
    sources = [dict(s, n=int(s["n"]), wr=number(s.get("wr")))
               for s in read_csv(run / "sources.csv") if s["bracket"] == bracket]
    summary = json.loads((run / "summary.json").read_text(encoding="utf8"))
    data = inspect_data(rows, sources, summary, bracket)
    esc = html.escape

    def percent(value):
        return "" if value in ("", None) else f"{float(value):.1f}%"

    def cell(value):
        return "<td>" + esc(str(value if value is not None else "")) + "</td>"

    body = []
    for r in rows:
        name = esc(r["card"], quote=True)
        color = COLORS.get(r["category"], COLORS["Utility"])[r["origin"] in ("Testboard", "GC candidate")]
        if r.get("assessment_status") == "OUT":
            color = "#EEEEEE"
        coverage = r.get("coverage") or (
            "Met" if r.get("coverage_target_met") == "True" else
            "Low N" if r.get("coverage_target_met") == "False" else "")
        values = [r["bracket"], r["origin"], r["category"], r.get("overall_n"),
                  percent(r.get("overall_wr"))]
        values.extend(v for m in ("drawn", "played", "t4")
                      for v in (r.get(m + "_n"), percent(r.get(m + "_wr"))))
        values.extend([r.get("rank_sum"), r.get("tutored_n"), percent(r.get("tutored_wr")),
                       coverage, r.get("assessment"), r.get("assessment_status"),
                       r.get("recommendation"), r.get("in_blocks"), r.get("out_blocks"),
                       r.get("out_games"), r.get("reason")])
        cells = cell(values[0]) + f'<td><button class="inspect-link" data-card="{name}">{name}</button></td>'
        cells += "".join(cell(v) for v in values[1:])
        body.append(f'<tr style="background:{color}">{cells}</tr>')
        if r.get("reason"):
            view = data[r["card"]]["brackets"][bracket]
            view["extra"] += " · " + r["reason"]

    composition = [r for r in read_csv(run / "composition.csv") if r["bracket"] == bracket]
    comp = ""
    if composition:
        comp = "<h2>Deck composition</h2><p>Counts in the starting deck. Associations are descriptive.</p>"
        comp += "<table><thead><tr>" + "".join(f'<th tabindex="0">{h}</th>' for h in
            ("Bracket", "Metric", "Count", "N", "WR")) + "</tr></thead><tbody>"
        for r in composition:
            comp += "<tr>" + "".join(cell(v) for v in
                (r["bracket"], r["metric"], r["count"], r["n"], percent(r.get("wr")))) + "</tr>"
        comp += "</tbody></table>"

    comparison = ""
    if summary.get("comparison"):
        comparison = "<h2>GC swap comparison</h2><p>Paired deck WR differences in percentage points.</p>"
        comparison += '<table><thead><tr><th tabindex="0">Card</th><th tabindex="0">Status</th><th tabindex="0">GC swap N</th><th tabindex="0">GC swap Δ</th></tr></thead><tbody>' 
        for r in summary["comparison"]:
            v = r.get("gc_replacement") or {}
            delta = (f'{v["delta_pp"]:+.1f} [{v["lo"]:+.1f}, {v["hi"]:+.1f}]'
                     if v.get("delta_pp") is not None else "")
            comparison += "<tr>" + "".join(cell(x) for x in
                (r["card"], r["status"], v.get("n", ""), delta)) + "</tr>"
        comparison += "</tbody></table>"

    links = []
    for filename, label in (("analysis.md", "Interpretation"), ("run.json", "Configuration"),
            ("blocks.json", "Blocks"), ("judgments.json", "Judgments"), ("cards.csv", "Full CSV"),
            ("sources.csv", "Access sources"), ("summary.json", "Summary"),
            ("selection.json", "Variants"), ("composition.csv", "Composition")):
        if (run / filename).exists():
            links.append(f'<a href="{filename}">{label}</a>')
    link_html = "<p>" + " · ".join(links) + "</p>" if links else ""
    outcomes = {k: v for k, v in summary.get("outcomes", {}).items() if k.startswith(bracket)}
    panel = attach("<body></body>", data).removeprefix("<body>").removesuffix("</body>")
    page = TEMPLATE.read_text(encoding="utf8")
    if summary.get("metric_schema") == "tutor-draw-separate-board-played-v2":
        page = page.replace(
            "Metric definitions follow the recorded cohort. Tutor Draw is reported separately. Played is conditional on use. Rank sum",
            "Drawn and T4 include natural draws and fetched lands. Other tutor "
            "access is reported under Tutor Draw. Played includes direct-to-board "
            "tutors, casts and land plays. Rank sum")
    page = page.replace("<title>MTG Decktester report template</title>",
                        "<title>" + esc(title or summary.get("report_title", f"Deck report · {bracket}")) + "</title>")
    slots = {
        "title": esc(title or summary.get("report_title", f"Deck report · {bracket}")),
        "description": esc(description or summary.get("description", "Results from the recorded test cohort.")),
        "links": link_html, "outcomes": "Outcomes · " + esc(str(outcomes)) if outcomes else "",
        "rows": "".join(body), "composition": comp, "comparison": comparison, "inspector": panel,
    }
    for name, content in slots.items():
        page = fill_slot(page, name, content)
    return page


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--bracket", choices=("B3", "B4"), required=True)
    p.add_argument("--title")
    p.add_argument("--description")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(render_run(a.run, a.bracket, a.title, a.description), encoding="utf8")
