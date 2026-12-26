"""Per-run combined card report for Lab JSONL logs."""
import argparse
import csv
import html
import json
import math
from collections import defaultdict
from pathlib import Path


def wilson(w, n):
    if not n:
        return None, None
    z = 1.96
    p = w / n
    d = 1 + z*z/n
    mid = (p + z*z/(2*n))/d
    radius = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return 100*(mid-radius), 100*(mid+radius)


def report(paths):
    cards = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    cohort = None
    seen = set()
    specs = {}
    outcomes = defaultdict(int)
    for path in paths:
        with path.open(encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                g = json.loads(line)
                outcomes[g.get("outcome", "missing")] += 1
                meta = g.get("swap_log")
                if not meta:
                    if g.get("outcome") in ("win", "loss", "draw"):
                        raise ValueError("Missing swap metadata")
                    continue
                if cohort is None:
                    cohort = meta["cohort"]
                if cohort != meta["cohort"]:
                    raise ValueError("Mixed cohorts")
                key = (tuple(sorted(meta["deck_slots"])), g["seed"])
                if key in seen:
                    raise ValueError("Duplicate game")
                seen.add(key)
                specs.update(meta["card_specs"])
                for name in meta["deck_slots"]:
                    cards[name]
                if g.get("outcome") not in ("win", "loss", "draw"):
                    continue
                win = int(g["outcome"] == "win")
                for name, rec in g["records"].items():
                    access = rec["access"]
                    natural = bool(access and (access[1] in ("opening", "turn")
                                              or str(access[1]).startswith("engine:")))
                    for metric, applies in (("overall", True), ("drawn", natural),
                                            ("played", rec["played"] is not None),
                                            ("t4", natural and access[0] <= 4)):
                        if applies:
                            cards[name][metric][0] += 1
                            cards[name][metric][1] += win
                for kind in ("land", "ramp", "unit"):
                    # Lab groups use mutually exclusive kinds; exclude commander.
                    n = sum(specs[k].get("is_" + kind, specs[k]["kind"] == kind)
                            for k in meta["deck_slots"][1:])
                    counts[kind][n][0] += 1
                    counts[kind][n][1] += win
    valid = sum(outcomes.get(k, 0) for k in ("win", "loss", "draw"))
    base_wr = 100 * outcomes.get("win", 0) / valid if valid else 0
    rows = []
    for name, metrics in sorted(cards.items()):
        row = dict(card=name, kind=specs[name]["kind"])
        if "origin" in specs[name]: row["origin"] = specs[name]["origin"]
        for metric in ("overall", "drawn", "played", "t4"):
            n, w = metrics.get(metric, [0, 0])
            row.update({metric+"_n": n, metric+"_wins": w,
                        metric+"_wr": 100*w/n if n else None})
            row[metric+"_ci_low"], row[metric+"_ci_high"] = wilson(w, n)
        row["coverage_target_met"] = row["drawn_n"] >= 100 and row["t4_n"] >= 40
        row["situationality_review"] = (
            "Review" if row["drawn_n"] >= 100 and
            (row["played_n"] / row["drawn_n"] < .35 or
             (row["played_n"] >= 20 and
              base_wr > 0 and abs(row["played_wr"] - row["drawn_wr"]) >= .25 * base_wr))
            else "Unassessed")
        rows.append(row)
    for metric in ("drawn", "played", "t4"):
        eligible = sorted((r for r in rows if r[metric+"_n"] >= 20),
                          key=lambda r: -r[metric+"_wr"])
        last, rank = None, None
        for i, row in enumerate(eligible, 1):
            if row[metric+"_wr"] != last:
                rank = i
                last = row[metric+"_wr"]
            row[metric+"_rank"] = rank
    for row in rows:
        ranks = [row.get(m+"_rank") for m in ("drawn", "played", "t4")]
        row["rank_sum"] = sum(ranks) if all(ranks) else None
    return dict(cohort=cohort, outcomes=dict(outcomes), base_wr=base_wr, cards=rows,
                composition={k: {n: dict(n=v[0], wins=v[1], wr=100*v[1]/v[0])
                                 for n,v in groups.items()} for k,groups in counts.items()})


def html_report(data):
    esc = lambda value: html.escape(str(value), quote=True)
    fields = ["card", "kind", "overall_wr", "overall_n", "drawn_wr", "drawn_n",
              "played_wr", "played_n", "t4_wr", "t4_n", "rank_sum",
              "drawn_ci_low", "drawn_ci_high", "played_ci_low", "played_ci_high", "t4_ci_low", "t4_ci_high",
              "drawn_rank", "played_rank", "t4_rank", "coverage_target_met", "situationality_review", "origin", "tag", "relative_effect"]
    colors = {"land": "#e5e7eb", "ramp": "#d5ead6", "unit": "#fff1d6",
              "counter": "#e7ddf3", "remove": "#e7ddf3",
              "protect": "#e7ddf3", "wipe": "#e7ddf3"}
    def cell(value):
        if value is None: return ""
        if isinstance(value, float): return f"{value:.2f}"
        return esc(value)
    header = "".join(f"<th><button type='button'>{esc(k)}</button></th>" for k in fields)
    body = []
    for row in data["cards"]:
        color = colors.get(row["kind"], "#dce9f4")
        if row["card"] == "Aragorn, the Uniter": color = "#ffe3ac"
        if row.get("origin") == "new":
            color = {"land":"#b8c0cc","ramp":"#93c59a","unit":"#e7c280",
                     "counter":"#ba9fd5","remove":"#ba9fd5","protect":"#ba9fd5",
                     "wipe":"#ba9fd5"}.get(row["kind"], "#9bbfdf")
        body.append(f"<tr style='background:{color}'>" +
                    "".join(f"<td>{cell(row.get(k))}</td>" for k in fields) + "</tr>")
    counts = []
    for kind, groups in data["composition"].items():
        for n, values in sorted(groups.items()):
            counts.append(f"<tr><td>{esc(kind)}</td><td>{n}</td><td>{values['n']}</td>"
                          f"<td>{values['wr']:.2f}%</td></tr>")
    return """<!doctype html><html lang="de"><meta charset="utf-8">
<title>MTG Swap Report</title><style>
body{font:15px system-ui,sans-serif;margin:24px;color:#202124}
table{border-collapse:collapse;margin:12px 0}td,th{padding:6px 10px;border:1px solid #ccd0d5;text-align:left}
th{background:#eee}button{cursor:pointer;border:0;background:transparent;font:inherit;font-weight:600}
</style><h1>MTG Swap Report</h1>""" + (
        f"<p>Kohorte {esc(data['cohort'])} · Deck-WR {data['base_wr']:.2f}%</p>"
        f"<p>Partien {esc(data['outcomes'])}</p>"
        f"<h2>Karten</h2><table id='cards'><thead><tr>{header}</tr></thead><tbody>"
        + "".join(body) + "</tbody></table><h2>Deckzusammensetzung</h2>"
        "<table><tr><th>Typ</th><th>Anzahl</th><th>N</th><th>WR</th></tr>"
        + "".join(counts) + """</table><script>
document.querySelectorAll('#cards th button').forEach((b,i)=>{
 let asc=true;b.addEventListener('click',()=>{
 const body=document.querySelector('#cards tbody');
 const rows=Array.from(body.rows);
 rows.sort((a,c)=>{let x=a.cells[i].textContent,y=c.cells[i].textContent;
 if(x===''||y==='')return x===y?0:x===''?1:-1;
 let d=!isNaN(Number(x))&&!isNaN(Number(y))?Number(x)-Number(y):x.localeCompare(y);
 return asc?d:-d});rows.forEach(r=>body.appendChild(r));asc=!asc;
 })});
</script></html>""")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("logs", nargs="+", type=Path)
    p.add_argument("--out", required=True, type=Path, help="New output directory")
    p.add_argument("--baseline", type=Path, help="Reference Lab deck for origin colours")
    p.add_argument("--regression", type=Path, help="Regression JSON for the same cohort")
    a = p.parse_args()
    data = report(a.logs)
    if a.baseline:
        from pilot import load
        base = set(load(a.baseline))
        for row in data["cards"]:
            row["origin"] = "existing" if row["card"] in base else "new"
    if a.regression:
        reg = json.loads(a.regression.read_text(encoding="utf8"))
        if reg["cohort"] != data["cohort"]:
            raise ValueError("Regression cohort mismatch")
        lookup = {c["card"]: c for c in reg["cards"]}
        for row in data["cards"]:
            c = lookup.get(row["card"], {})
            row["tag"] = c.get("tag")
            row["relative_effect"] = c.get("relative_effect")
    a.out.mkdir(exist_ok=False, parents=True)
    (a.out/"report.html").write_text(html_report(data), encoding="utf8")
    (a.out/"summary.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    fields = ["card", "kind"] + [m+"_"+v for m in ("overall","drawn","played","t4")
                                for v in ("n","wins","wr")] + ["drawn_rank","played_rank","t4_rank","rank_sum","coverage_target_met","situationality_review","origin","tag","relative_effect"] + [m+"_ci_"+v for m in ("overall","drawn","played","t4") for v in ("low","high")]
    with (a.out/"cards.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(data["cards"])


if __name__ == "__main__":
    main()
