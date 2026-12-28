"""Plan an unchanged-deck baseline. Planning never runs games."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def plan(deck, bracket, draws=1000, early=150, budget=40000):
    if bracket not in ("B3", "B4") or min(draws, early, budget) < 1:
        raise ValueError("Invalid bracket or coverage target")
    path = ROOT / "projects" / deck / "deck.txt"
    text = path.read_text(encoding="utf8")
    main = [s[2:] for s in text.split("[Maindeck]")[1].split("[Testboard]")[0].splitlines()
            if s.startswith("1 ")]
    if len(main) != 99 or len(set(main)) != 99:
        raise ValueError("Expected 99 unique mainboard cards")
    import hashlib
    return dict(command="Board Context Review Request", status="plan_only", deck=deck,
                bracket=bracket, mainboard=main,
                deck_sha256=hashlib.sha256(text.encode()).hexdigest(),
                swaps=0, drawn_target_per_card=draws, t4_target_per_card=early,
                max_games=budget, stopping="all mainboard cards meet both targets or budget",
                commander="separate", baseline_only=True,
                note="No sideboard card can have an unchanged-deck baseline.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--deck", default="aragorn")
    p.add_argument("--bracket", choices=["B3", "B4"], required=True)
    p.add_argument("--draws", type=int, default=1000)
    p.add_argument("--early", type=int, default=150)
    p.add_argument("--budget", type=int, default=40000)
    a = p.parse_args()
    print(json.dumps(plan(a.deck, a.bracket, a.draws, a.early, a.budget), indent=2))
