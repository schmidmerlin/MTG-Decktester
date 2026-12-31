"""Fail closed until the complete selected pool has game-path evidence."""
import json
import sys
from pathlib import Path
from .audit import HERE, ROOT, oracle
from .land_pilot import MODAL_LANDS
from tools.pool_readiness import check_pool

def run():
    sys.path.insert(0, str(ROOT / "tools"))
    from tools.deck_project import read_deck
    zones = read_deck(HERE / "deck.txt")
    names = zones["Commander"] + zones["Maindeck"] + zones["Testboard"]
    cards = oracle()
    errors = []
    from collections import Counter
    if any(c > 1 and n not in ("Island", "Mountain", "Plains") for n, c in Counter(names).items()):
        errors.append("Duplicate nonbasic names")
    for n in names:
        if n not in cards:
            errors.append("Missing Oracle: " + n)
        elif (cards[n]["legalities"]["commander"] != "legal"
              or set(cards[n]["color_identity"]) - set("URW")):
            errors.append("Illegal: " + n)
    if errors:
        return dict(ready=False, errors=errors)
    pilot = json.loads((HERE / "pilot_validation.json").read_text()).get("cards", {})
    missing_pilot = [n for n in names if not pilot.get(n, {}).get("tests")]
    shared = check_pool(ROOT, names, ["projects/gandalf/pilot_validation.json"])
    return dict(ready=shared["ready"] and not missing_pilot,
                missing_pilot=missing_pilot, shared=shared)

if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["ready"] else 1)
