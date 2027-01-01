"""Refresh the evidence register without granting automatic card approval."""
import csv
import json
from .audit import HERE


def main():
    with (HERE / "card_review.csv").open() as f:
        review = list(csv.DictReader(f))
    cards = {}
    for row in review:
        name = row["card"]
        tests = [row["test_reference"]] if row["test_reference"] else []
        if name == "Invasion of Tarkir":
            tests += ["test_battle.BattleTest"]
        if name in {"Arcane Signet", "Sol Ring", "Talisman of Creativity", "Fellwar Stone",
                    "Carnelian Orb of Dragonkind", "Dragonlord's Servant", "Dragonspeaker Shaman",
                    "Ruby Medallion", "Herald's Horn", "Urza's Incubator", "The Fire Crystal",
                    "Goldlust Triad", "Cavern-Hoard Dragon", "Hellkite Tyrant",
                    "Parapet Thrasher", "Shadowspear"}:
            tests += ["test_review_paths.ReviewPaths"]
        cards[name] = {"tests": tests, "game_path": row["review"],
                       "status": row["status"], "limitation": row["limitation"],
                       "approved": row["status"] == "path_tested" and bool(tests)}
    result = {"cards": cards, "full_deck_game_path": "12 diagnostic games, seeds 970000–970011",
              "steel_model": {"verified": False, "interface": "STEEL_INTERFACE.md",
                              "reason": "Independent opponent model integration not yet verified"}}
    (HERE / "pilot_validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
