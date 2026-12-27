"""Apply the requested B4 Drawn cutoff to the previously reviewed cohort.

This creates a new qualification snapshot. It does not edit the deck or source runs.
"""
import argparse
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "projects/aragorn"
SOURCE = PROJECT / "results/2026-12-27-b4-constrained4"
PREVIOUS = PROJECT / "results/2026-12-27-b4-requalification/review.json"
REFERENCE = "Aragorn and Arwen, Wed"


def read_rows(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    prior = {r["card"]: r for r in json.loads(PREVIOUS.read_text())}
    rows = read_rows(SOURCE / "cards.csv")
    by_name = {r["card"]: r for r in rows}
    threshold = Decimal(by_name[REFERENCE]["drawn_wr"])
    reviewed = {n for n, r in prior.items() if r["restricted_reviewed"] == "Yes"}
    if not reviewed <= set(by_name):
        raise ValueError("Reviewed cards missing from source")
    a.out.mkdir(parents=True, exist_ok=False)
    audit = []
    for row in rows:
        name = row["card"]
        old = prior.get(name, {})
        tag = old.get("tag", "")
        wr = Decimal(row["drawn_wr"]) if row.get("drawn_wr") else None
        applied = name in reviewed and wr is not None and wr < threshold
        new = "Weak" if applied else tag
        reason = old.get("decision_reason", row.get("reason", ""))
        if applied:
            reason = (f"Drawn {wr:.2f}% is below {REFERENCE} ({threshold}%). "
                      "Weak by the requested cutoff. Previous assessment: " + reason)
        row.update(assessment=new, assessment_status=("OUT" if new == "Weak" and row["origin"] == "Testboard"
                                                      else "Cutoff" if applied else "Carried"),
                   recommendation=("Review for replacement" if applied and row["origin"] == "Main"
                                   else "Pool exclusion" if new == "Weak" and row["origin"] == "Testboard" else ""),
                   reason=reason, qualification_previous=tag,
                   cutoff_reviewed="Yes" if name in reviewed else "No")
        audit.append(dict(card=name, origin=row["origin"], previous_tag=tag, tag=new,
                          drawn_wr=str(wr) if wr is not None else "", drawn_n=row.get("drawn_n", ""),
                          cutoff_applied=applied, reason=reason))
    write_rows(a.out / "cards.csv", rows)
    (a.out / "judgments.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
    for name in ("summary.json", "sources.csv", "composition.csv"):
        (a.out / name).write_bytes((SOURCE / name).read_bytes())
    changed = sum(r["previous_tag"] != r["tag"] for r in audit)
    (a.out / "analysis.md").write_text(
        "# Drawn cutoff review\n\n"
        f"Reference: {REFERENCE}, restricted Drawn WR {threshold}%. "
        f"Reviewed {len(reviewed)} cards from the preceding qualification, including "
        "cards held in the deck throughout the run. "
        f"{sum(r['cutoff_applied'] for r in audit)} fall strictly below the reference; "
        f"{changed} tags change to Weak. Cards without a Drawn WR are unchanged.\n\n"
        "This is a user-requested classification rule, not a causal effect estimate. "
        "Mainboard cards remain in the deck. Exceptions can be approved separately.\n\n"
        "Source: ../2026-12-27-b4-constrained4/report.html and "
        "../2026-12-27-b4-requalification/report.html. No new games were played.\n",
        encoding="utf8")
    notes = PROJECT / "reviews/b4_drawn_cutoff_exceptions.md"
    if notes.exists():
        with (a.out / "analysis.md").open("a", encoding="utf8") as f:
            f.write("\n" + notes.read_text(encoding="utf8"))
    sys.path.insert(0, str(ROOT / "tools"))
    from render_report_shell import render_run
    (a.out / "report.html").write_text(render_run(
        a.out, "B4", "Aragorn · B4 Drawn cutoff",
        f"Qualification cutoff: restricted Drawn WR below {threshold}% "
        f"({REFERENCE}). {changed} tags changed. No deck changes."), encoding="utf8")
    print(f"Reviewed {len(reviewed)}; changed {changed}")


if __name__ == "__main__":
    main()
