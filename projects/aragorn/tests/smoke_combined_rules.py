"""Diagnostic games for work-in-progress rules, not full-pool measurements."""
from collections import Counter
import json
from pathlib import Path
import run_combined_exploratory as r

def main():
    cards = sorted(r.combined_card_rules.TUTORS | {
        "Farewell", "Cyclonic Rift", "Seedborn Muse", "Survival of the Fittest"})
    removed = [n for n in r.engine.original_main if not r.is_land(n)][:len(cards)]
    variant = dict(id=0, removed=removed, added=cards)
    outcomes, played = Counter(), Counter()
    errors = []
    for index in range(12000, 12040):
        result = r.engine.task(("B4", variant, index))
        outcomes[result["outcome"]] += 1
        if result["outcome"] == "error":
            errors.append(result.get("error"))
        for n in cards:
            if result.get("records", {}).get(n, {}).get("played"):
                played[n] += 1
    print(json.dumps(dict(status="diagnostic_only", games=40, outcomes=outcomes,
                          played=played, errors=errors), indent=2))
    if errors:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
