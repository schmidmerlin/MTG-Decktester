"""Apply the requested Top 50 Drawn WR override to the named B4 review.

Historical B4 implementation. Its automatic Strong promotion is superseded
by the review signal in docs/REVIEW_SWAPS.md. Do not use for new reviews.
Rebuild the report from the frozen review, without running games. Use
--update-active to also update the current B4 manifest and card register.
"""
import argparse
import csv
import html
import json
import re
import shutil
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render_report_shell import render_run

SOURCE = PROJECT / "results/2026-12-27-b4-review-swaps"
RUN = PROJECT / "results/2026-12-27-b4-top50-drawn"
MIN_N = 100
TOP = 50


def read_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def read_csv(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def save_csv(path, rows, fields):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--update-active", action="store_true")
    args = parser.parse_args()
    rows = read_csv(SOURCE / "cards.csv")
    manual = read_json(PROJECT / "qualification_overrides_b4.json")
    eligible = [r for r in rows if r["origin"] in ("Main", "Testboard")
                and int(r["drawn_n"] or 0) >= MIN_N]
    eligible.sort(key=lambda r: (-Fraction(int(r["drawn_wins"]), int(r["drawn_n"])),
                                 -int(r["drawn_n"]), r["card"].casefold()))
    ranks = {r["card"]: i for i, r in enumerate(eligible, 1)}
    audit = []
    for r in rows:
        name = r["card"]
        rank = ranks.get(name)
        before = r["assessment"]
        status = r["assessment_status"]
        old_reason = r["reason"]
        in_top = rank is not None and rank <= TOP
        if name in manual:
            after = manual[name]["tag"]
            r["assessment_status"] = "User override"
            r["reason"] = manual[name]["reason"] + " Explicit user override takes precedence."
        elif in_top and before != "Strong":
            after = "Strong"
            r["assessment_status"] = "Top 50 override"
            r["reason"] = f"Top 50 Drawn WR override (rank {rank}, N={r['drawn_n']}). Previous assessment: {before}. {old_reason}"
        else:
            after = before
        r["assessment"] = after
        if after == "Strong" and status == "OUT":
            r["recommendation"] = "Retest pool"
        audit.append(dict(card=name, origin=r["origin"], drawn_wins=r["drawn_wins"],
                          drawn_n=r["drawn_n"], drawn_wr=r["drawn_wr"],
                          drawn_order=rank or "", top50="Yes" if in_top else "No",
                          previous=before, final=after, previous_status=status,
                          final_status=r["assessment_status"], previous_reason=old_reason,
                          reason=r["reason"]))
    RUN.mkdir(parents=True, exist_ok=True)
    for name in ("summary.json", "sources.csv", "composition.csv"):
        shutil.copy2(SOURCE / name, RUN / name)
    save_csv(RUN / "cards.csv", rows, list(rows[0]))
    save_csv(RUN / "top50_audit.csv", audit, list(audit[0]))
    save_json(RUN / "judgments.json", dict(source=str(SOURCE.relative_to(ROOT)),
              method="Drawn WR descending, then Drawn N descending, then card name ascending",
              minimum_drawn_n=MIN_N, top=TOP, user_overrides=manual, audit=audit))
    changed = [a for a in audit if a["previous"] != a["final"]]
    counts = {zone: dict(Counter(r["assessment"] for r in rows if r["origin"] == zone))
              for zone in ("Main", "Testboard")}
    save_json(RUN / "override_summary.json", dict(eligible=len(eligible), top=TOP,
              changes=len(changed), counts=counts, new_games=0, deck_changes=0,
              source=str(SOURCE.relative_to(ROOT))))
    note = ("# Aragorn B4 · Top 50 Drawn WR Override\n\n"
            "This is a reclassification of the existing restricted B4 sample. "
            "No new games or deck changes were made. Both mainboard and testboard "
            "are ranked together, excluding the commander and cards with fewer "
            "than 100 Drawn observations. Sort by exact Drawn wins/N, then higher "
            "N, then card name. Explicit user overrides take precedence. "
            "Other tags remain unchanged. Earlier evidence is preserved in the audit.\n\n"
            f"Eligible cards: {len(eligible)}. Changed tags: {len(changed)}.\n\n"
            "Drawn WR is conditional on being drawn and does not establish causal "
            "card strength. Ties at the boundary are resolved administratively.\n")
    (RUN / "analysis.md").write_text(note, encoding="utf8")
    page = render_run(RUN, "B4", "Aragorn · B4 Top 50 Drawn WR Override",
                      "Existing restricted B4 sample · no new games or deck changes")
    # Preserve the explicitly labelled full-cohort inspector for cards not
    # observed in the restricted retest, without using it for ranking.
    pattern = r'(<script id="inspect-json" type="application/json">)(.*?)(</script>)'
    match = re.search(pattern, page, re.S)
    previous = re.search(pattern, (SOURCE / "report.html").read_text(encoding="utf8"), re.S)
    payload, prior = json.loads(match[2]), json.loads(previous[2])
    for r in rows:
        name = r["card"]
        if not int(r["drawn_n"] or 0) and name in prior:
            old_view = prior[name]["brackets"]["B4"]
            if old_view["metrics"]["Drawn"]["n"]:
                payload[name]["brackets"]["B4"] = old_view
    encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    page = page[:match.start(2)] + encoded + page[match.end(2):]
    top_table = "<details><summary>Top 50 ranking and tag changes</summary><table><thead><tr>"
    top_table += "".join('<th tabindex="0">' + h + '</th>' for h in
                         ("Rank", "Card", "Origin", "Drawn WR", "N", "Previous", "Final"))
    top_table += "</tr></thead><tbody>"
    audit_by_name = {a["card"]: a for a in audit}
    for i, r in enumerate(eligible[:TOP], 1):
        a = audit_by_name[r["card"]]
        values = (i, r["card"], r["origin"], f'{float(r["drawn_wr"]):.2f}%',
                  r["drawn_n"], a["previous"], a["final"])
        top_table += "<tr>" + "".join("<td>" + html.escape(str(v)) + "</td>" for v in values) + "</tr>"
    top_table += "</tbody></table></details>"
    page = page.replace("</body>", '<section><h2>Override audit</h2><p>'
                        '<a href="top50_audit.csv">All card transitions</a> · '
                        '<a href="judgments.json">Decision data</a> · '
                        '<a href="override_summary.json">Summary</a></p>'
                        '<p>Top 50 by Drawn WR across both pools, N ≥ 100. '
                        'Ties use higher N, then card name. Explicit user overrides prevail.</p>'
                        + top_table + '</section></body>')
    (RUN / "report.html").write_text(page, encoding="utf8")
    if args.update_active:
        snapshot = [dict(card=r["card"], origin=r["origin"], assessment=r["assessment"],
                         assessment_status=r["assessment_status"], reason=r["reason"]) for r in rows]
        save_json(PROJECT / "qualification_b4_top50_drawn.json", snapshot)
        by_name = {r["card"]: r for r in rows}
        pool_path = PROJECT / "qualified_pool_b4.json"
        pool = read_json(pool_path)
        candidates = read_json(PROJECT / "accepted_exploratory_pool.json")["cards"]
        current = {c["name"]: c for c in pool["cards"]}
        pool["cards"] = [dict(current.get(c["name"], c), qualification=by_name[c["name"]]["assessment"])
                         for c in candidates if c["name"] in by_name
                         and by_name[c["name"]]["assessment"] in ("Strong", "Uncertain")]
        pool["description"] = "B4 active testboard after Top 50 Drawn WR override. OUT cards remain in the register."
        pool["qualification_source"] = "projects/aragorn/qualification_b4_top50_drawn.json"
        save_json(pool_path, pool)
        reg_path = PROJECT / "card_registry.csv"
        registry = read_csv(reg_path)
        for item in registry:
            r = by_name.get(item["card"])
            if not r or item["zone"] != "testboard":
                continue
            if r["assessment"] in ("Strong", "Uncertain"):
                if item["status"] == "out":
                    item["evidence"] = str((RUN / "top50_audit.csv").relative_to(ROOT))
                    item["reason"] = "Restored by Top 50 Drawn WR override. Previous exclusion retained in audit."
                item["status"] = "active"
            elif r["assessment"] == "Weak":
                item["status"] = "out"
        save_csv(reg_path, registry, list(registry[0]))
    print(json.dumps(dict(eligible=len(eligible), changed=len(changed), counts=counts)))


if __name__ == "__main__":
    main()
