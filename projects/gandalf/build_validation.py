"""Index the active V1 deck against executable game-path and focused tests."""
import json
from .audit import HERE
from .run_b3 import deck

def main():
    zones = deck()
    base = "projects/gandalf/tests/test_v1.py::V1Paths."
    old = "projects/gandalf/tests/test_card_paths.py::CardPaths."
    focused = {
        "Path of the Pyromancer": "test_pyromancer",
        "Wheel of Fortune": "test_wheels", "Tolarian Winds": "test_wheels",
        "Chart a Course": "test_chart_and_tutors", "Personal Tutor": "test_chart_and_tutors",
        "High Tide": "test_high_tide_and_silence", "Silence": "test_high_tide_and_silence",
        "Great Train Heist": "test_great_train_additional_cost_and_timing",
        "Savage Beating": "test_savage_beating_requires_combat_and_entwine_payment",
        "Massimo, the Magician": "test_massimo_links_and_casts_copy_on_hit",
        "Emry, Lurker of the Loch": "test_emry_mill_and_affinity",
        "Kwain, Itinerant Meddler": "test_kwain_tithe_and_sculpture",
        "Smothering Tithe": "test_kwain_tithe_and_sculpture",
        "Sygg, Wanderwine Wisdom": "test_sygg_enter_and_transform",
        "Surge to Victory": "test_surge_and_sundering",
        "Sundering Eruption": "test_surge_and_sundering",
    }
    cards = {}
    for name in dict.fromkeys(zones["Commander"] + zones["Maindeck"]):
        tests = [base + "test_every_selected_card_game_path"]
        if name in focused:
            tests.append(base + focused[name])
        cards[name] = dict(rules=["projects/gandalf/v1_cards.py", "projects/gandalf/playable.py",
                                  "projects/gandalf/effects.py", "projects/gandalf/mana.py",
                                  "projects/gandalf/land_pilot.py"], tests=tests)
    (HERE / "pilot_validation.json").write_text(json.dumps(
        dict(status="V1 executable paths and focused checks", cards=cards),
        indent=2, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main()
