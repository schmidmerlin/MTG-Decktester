"""Export the completed four-cut Gandalf round without generating games."""
import json
import shutil
import sys
from pathlib import Path
from .throughput_round2 import REFERENCE
from .export_throughput_report import export


def main(root):
    root = Path(root)
    m = json.loads((root/"manifest.json").read_text())
    if m["status"] != "finished" or m["pilot"] != "LoopSafePilot":
        raise ValueError("Expected the completed loop-safe cohort")
    ref = json.loads(REFERENCE.read_text())
    if len(ref["cut_candidates"]) != 4 or m["baseline"] != ref["main"]:
        raise ValueError("Reference mismatch")
    shutil.copyfile(REFERENCE, root/"reference.json")
    def listing(key):
        return "\n".join(f"- {r['card']} — {r['drawn_wr']:.2f}% (N={r['drawn_n']})" for r in ref[key])
    (root/"analysis.md").write_text(
        "# Gandalf B3 round 2\n\n"
        "Ten highest Drawn WR candidates promoted, ten lowest eligible main nonlands "
        "removed, all ten retained in the test pool. Only the four lowest remaining "
        "incoming candidates were cut. The test pool contains 22 cards.\n\n"
        "## Promoted\n"+listing("promoted")+"\n\n## Returned to pool\n"+listing("removed")+
        "\n\n## Cut from pool\n"+listing("cut_candidates")+
        "\n\n22 variants × 500 games, three nonland swaps each, three appearances per "
        "candidate. B3 legality and land count preserved. The original active deck "
        "file is unchanged. LoopSafePilot retargets repeated Naru/copy chains where "
        "possible. Seed 1000448 exposed the original loop. Earlier aborted cohorts "
        "are excluded. Regression uses L2 logistic composition, seat and pod with "
        "60 shared-seed bootstrap repetitions. Model estimates are associations, "
        "not causal individual effects. Drawn WR is conditional on access.\n")
    export(root)
    page = root/"report/report.html"
    text = page.read_text()
    summary = json.loads((root/"report/summary.json").read_text())["outcomes"]
    text = text.replace("26 variants × 500 games", f"{len(m['variants'])} variants × 500 games")
    text = text.replace("12,888 decided games, 112 limits excluded",
        f"{sum(summary.get(k,0) for k in ('win','loss','draw')):,} decided games, {summary.get('limit',0)} limits excluded")
    text = text.replace("Each incoming card occurs in three variants.", "Each pool card occurs in three variants. Four prior candidates were cut.")
    text = text.replace("Gandalf B3 · Three-swap N500", "Gandalf B3 · Round 2 · Three-swap N500")
    page.write_text(text)
    shutil.copyfile(root/"reference.json", root/"report/reference.json")


if __name__ == "__main__":
    main(sys.argv[1])
