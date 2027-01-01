"""Validate the unchanged submitted list against the recorded Oracle snapshot."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def audit():
    names = []
    for line in (HERE / "baseline.txt").read_text().splitlines():
        if line.strip():
            count, name = line.split(" ", 1)
            names.extend([name] * int(count))
    cards = json.loads((HERE / "oracle.json").read_text())
    errors = []
    if len(names) != 100:
        errors.append("Expected 100 cards")
    if names[-1] != "Sarkhan, Soul Aflame":
        errors.append("Unexpected commander")
    for name, count in Counter(names).items():
        if count > 1 and name not in ("Island", "Mountain"):
            errors.append("Duplicate: " + name)
        card = cards.get(name)
        if card is None:
            errors.append("Missing Oracle: " + name)
        elif card["legalities"]["commander"] != "legal" or set(card["color_identity"]) - set("UR"):
            errors.append("Illegal: " + name)
    return {"cards": len(names), "unique": len(set(names)), "errors": errors}


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result["errors"]))
