"""Build the complete Aragorn B4 Review Swaps audit from existing results."""
import argparse
import csv
import html
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
RETEST = RESULTS / "2026-12-27-b4-constrained4"


def load_json(path):
    return json.loads(path.read_text(encoding="utf8"))


def write_csv(path, rows, fields=None):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    stages = [
        ("pre_retest", PROJECT / "qualitative_review_b4.json", "tag"),
        ("full_requalification", RESULTS / "2026-12-27-b4-requalification/review.json", "tag"),
        ("drawn_cutoff", PROJECT / "qualification_b4_drawn_cutoff.json", "tag"),
    ]
    stage_maps = {label: {r["card"]: r for r in load_json(path)}
                  for label, path, _ in stages}
    config = load_json(RETEST / "run.json")
    selection = load_json(RETEST / "selection.json")
    blocks = {b["id"]: b for b in load_json(RETEST / "blocks.json")}
    if {s["id"] for s in selection} != set(blocks):
        raise ValueError("Selection and block IDs differ")
    tested = []
    for s in selection:
        b = blocks[s["id"]]
        tested.append(dict(block=s["id"], games=b["games"], valid=b["valid"],
                           added=json.dumps(s["added"], ensure_ascii=False),
                           removed=json.dumps(s["removed"], ensure_ascii=False),
                           deck_sha256=s["deck_sha256"]))
    with tempfile.TemporaryDirectory() as tmp:
        signal = Path(tmp) / "signal"
        subprocess.run([sys.executable, str(Path(__file__).with_name("review_swap_signals.py")),
                        "--out", str(signal)], check=True)
        a.out.mkdir(parents=True, exist_ok=False)
        for f in signal.iterdir():
            shutil.copy2(f, a.out / f.name)
    with (a.out / "cards.csv").open(encoding="utf8", newline="") as f:
        final = list(csv.DictReader(f))
    signal_audit = {r["card"]: r for r in load_json(a.out / "judgments.json")["review"]}
    history = []
    for r in final:
        name = r["card"]
        if r["origin"] == "Commander":
            continue
        h = dict(card=name, origin=r["origin"])
        for label, _, field in stages:
            h[label] = stage_maps[label].get(name, {}).get(field, "")
        signal = signal_audit.get(name, {})
        overridden = r["assessment_status"] == "User override"
        h["signal_review"] = signal.get("previous", r["assessment"]) if overridden else r["assessment"]
        h["user_override"] = r["assessment"] if overridden else ""
        h["final"] = r["assessment"]
        h["final_status"] = r["assessment_status"]
        h["final_reason"] = r["reason"]
        history.append(h)
    write_csv(a.out / "qualification_history.csv", history)
    write_csv(a.out / "tested_swaps.csv", tested)
    write_csv(a.out / "deck_change_decisions.csv", [],
              ["out", "in", "status", "reason", "evidence"])
    counts = {}
    for label in ("pre_retest", "full_requalification", "drawn_cutoff",
                  "signal_review", "final"):
        counts[label] = {
            origin: dict(Counter(r[label] for r in history if r["origin"] == origin))
            for origin in ("Main", "Testboard")}
    transitions = Counter((r["origin"], r["pre_retest"], r["final"]) for r in history)
    transition_rows = [dict(origin=o, before=b, after=f, cards=n)
                       for (o, b, f), n in sorted(transitions.items())]
    summary = dict(stages=counts, transitions=transition_rows, retest=dict(
        games_completed=config["games_completed"], outcomes=config["outcomes"],
        blocks=config["blocks"], swaps_per_side=config["swaps"],
        incoming_candidates=len(config["in_pool"]), outgoing_candidates=len(config["out_pool"]),
        selection_seed=config["selection_seed"], game_seed_start=config["game_seed_start"],
        land_count=config["land_count"]), approved_deck_changes=0,
        note="Tested sets are not approved deck replacements or individual pairs.")
    (a.out / "review_swaps_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    note = ("# Review Swaps · Aragorn B4\n\n"
            "This review reuses the completed constrained retest. No new games or "
            "approved deck replacements are recorded.\n\n"
            f"The retest had {config['games_completed']} attempts across "
            f"{config['blocks']} blocks, with {config['swaps']} cards exchanged "
            "per side. See tested_swaps.csv for every tested set and deck hash. "
            "These are simultaneous sets, not individual pairs.\n\n"
            "qualification_history.csv records every card before the retest, "
            "after full requalification, after the cutoff and after signal review "
            "and user overrides. The mainboard cutoff was reverted. "
            "Rhystic Study is Uncertain by user override. "
            "Teferi's Protection, Chrome Mox and Cyclonic Rift remain pending.\n\n"
            "deck_change_decisions.csv is empty because no individual deck "
            "changes were approved. See judgments.json for signal decisions.\n\n"
            "Stage counts\n\n```json\n" + json.dumps(counts, indent=2) + "\n```\n")
    (a.out / "analysis.md").write_text(note, encoding="utf8")
    page = (a.out / "report.html").read_text(encoding="utf8")
    page = page.replace("Aragorn · B4 Swap Signal Review", "Aragorn · B4 Review Swaps")
    def cells(values):
        return "".join("<td>" + html.escape(str(v)) + "</td>" for v in values)
    section = ("<h2>Review Swaps · before and after</h2>"
               "<p>Completed retest reused. No new games or approved deck swaps.</p>"
               '<p><a href="qualification_history.csv">Card history</a> · '
               '<a href="tested_swaps.csv">All tested swaps</a> · '
               '<a href="deck_change_decisions.csv">Deck decisions</a> · '
               '<a href="review_swaps_summary.json">Stage counts and retest</a></p>')
    section += "<h3>Before retest to final</h3><table><thead><tr>"
    section += "".join('<th tabindex="0">' + h + "</th>" for h in
                       ("Origin", "Before", "Final", "Cards")) + "</tr></thead><tbody>"
    for r in transition_rows:
        section += "<tr>" + cells(r.values()) + "</tr>"
    section += "</tbody></table>"
    section += "<details><summary>All card transitions</summary><table><thead><tr>"
    section += "".join('<th tabindex="0">' + h + "</th>" for h in
                       ("Card", "Origin", "Before retest", "Requalified", "Cutoff",
                        "Signal review", "User override", "Final", "Status", "Reason")) + "</tr></thead><tbody>"
    for r in history:
        section += "<tr>" + cells(r.values()) + "</tr>"
    section += "</tbody></table></details>"
    section += ("<details><summary>All tested swap sets</summary><p>Added and removed "
                "lists are sets, not paired replacements.</p><table><thead><tr>")
    section += "".join('<th tabindex="0">' + h + "</th>" for h in
                       ("Block", "Games", "Valid", "Added", "Removed", "Deck hash"))
    section += "</tr></thead><tbody>"
    for r in tested:
        section += "<tr>" + cells(r.values()) + "</tr>"
    section += "</tbody></table></details>"
    page = page.replace("</body>", section + "</body>")
    (a.out / "report.html").write_text(page, encoding="utf8")
    print(f"Recorded {len(history)} card histories and {len(tested)} tested sets")


if __name__ == "__main__":
    main()
