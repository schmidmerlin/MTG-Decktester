"""Record code references as leads, without inferring executable coverage."""
import csv
from pathlib import Path
from .audit import ROOT, HERE, oracle, ALIASES, submitted

def generate():
    zones, cards = submitted(), oracle()
    paths = [p for folder in ("baseline_v06/engine", "baseline_v06/Lab", "projects/aragorn",
                               "projects/zurgo") for p in (ROOT / folder).rglob("*.py")
             if not any(x in p.parts for x in ("results", "__pycache__", "experiments", "history"))]
    texts = [(p.relative_to(ROOT).as_posix(), p.read_text(errors="replace")) for p in paths]
    rows = []
    for zone, names in zones.items():
        for original in names:
            n = ALIASES.get(original, original)
            refs = [p for p, text in texts if n in text]
            rows.append(dict(card=n, submitted_zone=zone, oracle_id=cards[n]["oracle_id"],
                             code_references=" | ".join(sorted(refs)),
                             verification="requires Gandalf game-path verification"))
    with (HERE / "implementation_inventory.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    generate()
