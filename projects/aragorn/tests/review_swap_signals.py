"""Review Strong swapboard cards using separate B4 cohorts and authored decisions."""
import argparse
import csv
import html
import re
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "projects/aragorn"
RESULTS = PROJECT / "results"
CUTOFF = RESULTS / "2026-12-27-b4-drawn-cutoff"
FULL = RESULTS / "2026-12-27-b4-integrated"
RESTRICTED = RESULTS / "2026-12-27-b4-constrained4"
PRIOR = RESULTS / "2026-12-27-b4-requalification"

# These decisions are specific to this review. Pending confirmation never changes a tag.
DECISIONS = {
    "Beast Within": ("Uncertain", "Broad removal, but Played is much lower than Drawn and the 3/3 concession matters."),
    "Get Lost": ("Uncertain", "Efficient removal, but Played lags Drawn and T4; the opponent receives two Maps."),
    "Teferi's Protection": ("Strong", "Confirmation requested. Phasing protects broadly; Played is high but N=27 and T4 is middling."),
    "Chrome Mox": ("Strong", "Confirmation requested. Free coloured mana is valuable, but observed metrics are mixed and actual mana use is not isolated."),
    "Cyclonic Rift": ("Strong", "Confirmation requested. Flexible bounce and overload are valuable; low T4 may reflect its late role."),
    "Rhystic Study": ("Strong", "Confirmation requested. Drawn and Played are above their medians, while T4 is lower; repeatable draw remains valuable."),
}


def read_csv(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def high_limits(rows):
    limits = {}
    for metric, minimum in (("drawn", 100), ("played", 40), ("t4", 40)):
        values = [float(r[metric + "_wr"]) for r in rows.values()
                  if r["origin"] == "Testboard" and r.get(metric + "_wr")
                  and int(r[metric + "_n"]) >= minimum]
        limits[metric] = statistics.quantiles(values, n=4, method="inclusive")[2]
    return limits


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    previous = {r["card"]: r for r in json.loads((CUTOFF / "judgments.json").read_text())}
    pre_cutoff = {r["card"]: r for r in json.loads((PRIOR / "review.json").read_text())}
    cohorts = {key: {r["card"]: r for r in read_csv(path / "cards.csv")}
               for key, path in (("restricted", RESTRICTED), ("full", FULL))}
    limits = {key: high_limits(rows) for key, rows in cohorts.items()}
    rows = read_csv(CUTOFF / "cards.csv")
    overrides_path = PROJECT / "qualification_overrides_b4.json"
    overrides = json.loads(overrides_path.read_text()) if overrides_path.exists() else {}
    audit = []
    for row in rows:
        name = row["card"]
        old = previous[name]
        tag = old["tag"]
        reason = old["reason"]
        status = row["assessment_status"]
        if row["origin"] == "Main":
            tag = pre_cutoff[name]["tag"]
            reason = pre_cutoff[name]["decision_reason"]
            status = "Restored" if tag != old["tag"] else "Carried"
        if row["origin"] == "Testboard" and old["tag"] == "Strong":
            cohort = "restricted" if cohorts["restricted"][name].get("drawn_wr") else "full"
            source = cohorts[cohort][name]
            high = [k for k, minimum in (("drawn", 100), ("played", 40), ("t4", 40))
                    if source.get(k + "_wr") and int(source[k + "_n"]) >= minimum
                    and float(source[k + "_wr"]) >= limits[cohort][k]]
            decision, explanation = DECISIONS.get(name, (
                "Strong", "High relative signal in at least one metric: " + ", ".join(high) + "."))
            if not high and name not in DECISIONS:
                raise ValueError(f"Unreviewed mixed signal: {name}")
            tag, reason = decision, explanation
            status = "Confirmation pending" if name in DECISIONS and tag == "Strong" else "Reviewed"
            if name in overrides:
                override = overrides[name]
                if override["tag"] not in ("Strong", "Uncertain", "Weak"):
                    raise ValueError(f"Invalid user override for {name}")
                tag, reason, status = override["tag"], override["reason"], "User override"
            entry = dict(card=name, cohort=cohort, previous=old["tag"], tag=tag,
                         high_metrics=high, reason=reason,
                         confirmation_required=status == "Confirmation pending")
            for k in ("drawn", "played", "t4"):
                entry[k + "_wr"] = source.get(k + "_wr", "")
                entry[k + "_n"] = source.get(k + "_n", "")
            audit.append(entry)
        row.update(assessment=tag, assessment_status=status, reason=reason,
                   recommendation=("Confirm before changing" if status == "Confirmation pending"
                                   else "Retain" if tag == "Strong"
                                   else "Continue review" if tag == "Uncertain"
                                   else "Pool exclusion" if row["origin"] == "Testboard" else ""))
    if len(audit) != 29:
        raise ValueError("Strong swapboard scope changed; review decisions before rerunning")
    a.out.mkdir(parents=True, exist_ok=False)
    with (a.out / "cards.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (a.out / "judgments.json").write_text(json.dumps(
        {"review": audit, "quartile_thresholds": limits}, ensure_ascii=False, indent=2) + "\n")
    for file in ("summary.json", "sources.csv", "composition.csv"):
        (a.out / file).write_bytes((CUTOFF / file).read_bytes())
    notes = PROJECT / ("reviews/b4_swap_signal_review_confirmed.md" if overrides else
                       "reviews/b4_swap_signal_review.md")
    (a.out / "analysis.md").write_text(notes.read_text())
    sys.path.insert(0, str(ROOT / "tools"))
    from render_report_shell import render_run
    page = render_run(a.out, "B4", "Aragorn · B4 Swap Signal Review",
        f"Strong swapboard review. {sum(r['tag'] != r['previous'] for r in audit)} "
        f"tags moved to Uncertain; {sum(r['confirmation_required'] for r in audit)} "
        "await confirmation. Mainboard tags restored. No deck changes.")
    # Expose the actual source cohort for cards absent from the restricted run.
    from single_bracket_view import inspect_data
    full_sources = read_csv(FULL / "sources.csv")
    full_summary = json.loads((FULL / "summary.json").read_text())
    full_data = inspect_data(list(cohorts["full"].values()), full_sources, full_summary, "B4")
    match = re.search(r'(<script id="inspect-json" type="application/json">)(.*?)(</script>)',
                      page, flags=re.S)
    payload = json.loads(match[2])
    evidence = "<h2>Strong swapboard signal evidence</h2><p>Each row uses one cohort only.</p>"
    evidence += "<table><thead><tr>" + "".join(
        '<th tabindex="0">' + h + "</th>" for h in
        ("Card", "Cohort", "Drawn WR / N", "Played WR / N", "T4 WR / N", "Decision")) + "</tr></thead><tbody>"
    for entry in audit:
        name = entry["card"]
        if entry["cohort"] == "full":
            view = full_data[name]["brackets"]["B4"]
            view["extra"] += " · Full cohort; no restricted observations. " + entry["reason"]
            payload[name]["brackets"]["B4"] = view
        vals = [name, entry["cohort"]]
        for key in ("drawn", "played", "t4"):
            wr, n = entry[key + "_wr"], entry[key + "_n"]
            vals.append(f"{float(wr):.1f}% / {n}" if wr else "—")
        vals.append("Confirm" if entry["confirmation_required"] else entry["tag"])
        evidence += "<tr>" + "".join("<td>" + html.escape(str(v)) + "</td>" for v in vals) + "</tr>"
    evidence += "</tbody></table>"
    encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).replace("<", "\u003c")
    page = page[:match.start(2)] + encoded + page[match.end(2):]
    page = page.replace("</body>", evidence + "</body>")
    (a.out / "report.html").write_text(page, encoding="utf8")
    print("Reviewed", len(audit), "changed", sum(r["previous"] != r["tag"] for r in audit))


if __name__ == "__main__":
    main()
