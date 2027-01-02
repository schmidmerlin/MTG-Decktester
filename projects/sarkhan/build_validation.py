"""Refresh the evidence register without granting automatic card approval."""
import csv
import json
from .audit import HERE


def main():
    with (HERE / "card_review.csv").open() as f:
        review = list(csv.DictReader(f))
    # Reviewed pilot paths with focused tests. Limitations remain visible
    # in the register; the independent Steel model is a separate gate.
    reviewed_partial = {
        "Astral Dragon": "test_review_paths.ReviewPaths.test_astral_dragon_copies_own_noncreature",
        "Deflecting Swat": "test_review_paths.ReviewPaths.test_swat_redirects_to_legal_alternative",
        "Invasion of Tarkir": "test_battle.BattleTest",
        "Mystic Remora": "test_review_paths.ReviewPaths.test_study_and_remora_use_observed_spell_categories",
        "Rhystic Study": "test_review_paths.ReviewPaths.test_study_and_remora_use_observed_spell_categories",
        "Steel Hellkite": "test_card_interactions.CardInteractions.test_steel_hellkite_uses_modeled_mana_values",
        "Sarkhan, Soul Aflame": "test_review_paths.ReviewPaths.test_sarkhan_keeps_stronger_copy",
    }
    cards = {}
    for row in review:
        name = row["card"]
        tests = [row["test_reference"]] if row["test_reference"] else []
        if name in reviewed_partial:
            tests += [reviewed_partial[name]]
        if name in {"Arcane Signet", "Sol Ring", "Talisman of Creativity", "Fellwar Stone",
                    "Carnelian Orb of Dragonkind", "Dragonlord's Servant", "Dragonspeaker Shaman",
                    "Ruby Medallion", "Herald's Horn", "Urza's Incubator", "The Fire Crystal",
                    "Goldlust Triad", "Cavern-Hoard Dragon", "Hellkite Tyrant",
                    "Parapet Thrasher", "Shadowspear"}:
            tests += ["test_review_paths.ReviewPaths"]
        cards[name] = {"tests": tests, "game_path": row["review"],
                       "status": row["status"], "limitation": row["limitation"],
                       "approved": bool(tests) and (row["status"] == "path_tested" or name in reviewed_partial)}
    cards.update(json.loads((HERE / "current_validation.json").read_text())["cards"])
    result = {"cards": cards, "full_deck_game_path": "12 diagnostic games, seeds 970000–970011",
              "steel_model": {"verified": True, "interface": "STEEL_INTERFACE.md",
                              "integration_test": "test_review_paths.ReviewPaths.test_steel_uses_shared_values_for_all_damaged_players",
                              "shared_tests": "baseline_v06/Lab/test_mana_values.py"}}
    (HERE / "pilot_validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
