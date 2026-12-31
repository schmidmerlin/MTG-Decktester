"""Build the standard Pages report from the saved Gandalf exploration. No simulation."""
import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from render_report_shell import render_run
from report_validation import validate_report

RAMP = {
    "Arcane Signet", "Fellwar Stone", "Izzet Signet", "Sol Ring",
    "Talisman of Conviction", "Talisman of Creativity", "Talisman of Progress",
    "Jeska's Will", "Big Score", "Unexpected Windfall", "Storm-Kiln Artist",
    "Relic of Legends", "Smothering Tithe", "Baral, Chief of Compliance",
}
INTERACTION = {
    "An Offer You Can't Refuse", "Arcane Denial", "Deflecting Swat",
    "Mana Drain", "Path to Exile", "Swan Song", "Swords to Plowshares",
    "Blasphemous Act", "Flame of Anor", "Raise the Palisade",
    "Urza's Ruinous Blast", "Counterspell", "Dovin's Veto", "Boros Charm",
    "Fierce Guardianship", "Force of Will", "Silence", "Teferi's Protection",
}


def category(row):
    if row["origin"] == "commander":
        return "Commander"
    line = row["category"]
    if "Land" in line:
        return "Land"
    if row["card"] in RAMP:
        return "Mana/Ramp"
    if row["card"] in INTERACTION:
        return "Interaction/Protection"
    if "Creature" in line:
        return "Creature"
    return "Utility"


def build(source, dest):
    source, dest = Path(source), Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((source / "manifest.json").read_text())
    with (source / "cards.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = list(reader.fieldnames) + ["type_line"], list(reader)
    for row in rows:
        row["type_line"] = row["category"]
        row["category"] = category(row)
        row["origin"] = {"main": "Main", "candidate": "Testboard",
                         "commander": "Commander"}[row["origin"]]
        if row["origin"] == "Testboard":
            row["coverage"] = ("Met" if int(row["drawn_n"]) >= 100 and
                               int(row["t4_n"]) >= 40 else "Low N")
        else:
            row["coverage"] = ""
    fields.append("coverage")
    with (dest / "cards.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (dest / "sources.csv").write_text("bracket,card,origin,source,n,wr\n")
    (dest / "composition.csv").write_text("bracket,metric,count,n,wr\n")
    for name in ("selection.json",):
        shutil.copyfile(source / name, dest / name)
    run = {k: v for k, v in manifest.items() if k != "blocks"}
    run["block_count"] = len(manifest["blocks"])
    run["selection_history"] = "Full blocks.json and manifest.json in project results"
    (dest / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    summary = json.loads((source / "summary.json").read_text())
    summary["outcomes"] = {"B3": summary["outcomes"]}
    summary["report_title"] = "Gandalf · B3 · Full-pool exploratory swaps"
    summary["description"] = (
        "3,835 games · 521 variants · 10-card swaps · original list unchanged. "
        "All compatible variant games are pooled per card. Candidate coverage target "
        "100 Drawn / 40 T4. Tutor access and draw ordinals were not recorded separately. "
        "Land metrics include successful fetch access; other cards use natural draws. "
        "23 limits excluded; 854 wins, 2,958 losses. Global decided WR 22.40%. "
        "Reference: original Gandalf B3 list. The first 397 blocks used the original "
        "selector; subsequent blocks used the corrected constrained selector."
    )
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (dest / "analysis.md").write_text(
        "# Gandalf B3 exploration\n\n"
        "The 191-card table pools observations across variants in which each card "
        "was in the starting deck. 99 main, one commander and 91 candidates. "
        "The commander is excluded from Drawn and T4. WRs exclude technical limits. "
        "The 521 variants used ten simultaneous swaps, so these conditional rates "
        "do not establish individual replacement effects. The selection procedure "
        "changed after a recovered selector failure; see POOL_REVIEW.md. "
        "Tutor access, first-access sources and draw ordinals were not recorded. "
        "No separate composition breakdown was recorded for this report.\n\n"
        "## Recommended next steps\n\n"
        "1. **Preferred: Sequential Swaps.** Use the original B3 list and a small "
        "shortlist reviewed for mana curve, role and all three WRs. Confirm concrete "
        "replacements with matched seeds, at most 300 games per variant and a "
        "fresh combined validation if warranted. The exploration cannot isolate swaps.\n"
        "2. **Review Proposed Swaps** only after paired results support a combination. "
        "Keep the active list unchanged until approval.\n"
        "3. **Pause** if candidates cannot be separated by role or evidence. "
        "No extra simulation is started by this report.\n")
    page = render_run(dest, "B3")
    page = page.replace(
        "Drawn includes opening and natural extra draws. T4 is natural access by turn 4.",
        "Drawn includes the retained opening hand and natural draws. T4 ends at the "
        "pilot's fourth turn. For lands, successful fetch access also counts.")
    # The exploration did not record tutor events. Do not display placeholder
    # zeroes as measured observations in the inspector.
    def omit_unrecorded(match):
        records = json.loads(match.group(2))
        for record in records.values():
            record["brackets"]["B3"]["metrics"].pop("Tutored", None)
        payload = json.dumps(records, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
        return match.group(1) + payload + match.group(3)
    page = re.sub(r'(<script id="inspect-json" type="application/json">)(.*?)(</script>)',
                  omit_unrecorded, page, flags=re.S)
    page = page.replace("</body>",
        "<h2>Next steps</h2><p><strong>Preferred · Sequential Swaps.</strong> "
        "Review Hermes, Overseer of Elpis and Alisaie Leveilleur for the Wizard "
        "plan before choosing replacements. Their rank sums are 25 and 40. "
        "Compare legal nonland replacements against the unchanged B3 reference "
        "with matched seeds, up to 300 games per variant. High-cost spells need "
        "a separate curve check.</p>"
        "<p><strong>2 · Review Proposed Swaps.</strong> Approve a combination "
        "only after paired and combined validation. "
        "<strong>3 · Pause.</strong> If role fit or paired evidence is weak, "
        "retain the original list. No games were run for this report.</p></body>")
    (dest / "report.html").write_text(page)
    validate_report(dest, [r["card"] for r in rows],
                    [r["card"] for r in rows if r["origin"] == "Testboard"],
                    bracket="B3", require_coverage=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=ROOT / "projects/gandalf/results/pool_b3_exploration")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    build(args.source, args.out)
