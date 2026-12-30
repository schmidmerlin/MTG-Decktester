"""Build the explicit pool-to-executable-test index from card paths."""
import json
from .audit import HERE, oracle
from .run_b3 import deck
from .rules import spell_type
from .spell_policy import COUNTERS

def main():
    z, data = deck(), oracle()
    prefix = "projects/gandalf/tests/test_card_paths.py::CardPaths."
    ext = "projects/gandalf/tests/test_extended.py::ExtendedPaths."
    def case(n):
        types = set(spell_type(data[n]).split())
        if "Land" in types:
            return [prefix+"test_land_paths"]
        if types & {"Instant", "Sorcery"}:
            tests = [prefix+("test_counter_paths" if n in COUNTERS else
                             "test_spell_resolution_paths")]
            if n == "Deflecting Swat":
                tests = [ext+"test_swat_free_only_with_commander"]
            if n == "Improvisation Capstone":
                tests.append(ext+"test_paradigm_exiles_and_casts_at_main")
            return tests
        tests = [prefix+"test_permanent_cast_paths"]
        if n == "Gandalf, Goblins' Bane":
            tests.append(ext+"test_adventure_permissions_and_gandalf")
        if n == "Glamdring, Foe-hammer":
            tests.append(ext+"test_gleam_mills_and_returns_spells")
        return tests
    cards = {}
    for n in z["Commander"] + z["Maindeck"] + z["Testboard"]:
        tests = case(n)
        if n == "Gandalf, Party Guest":
            tests.append("projects/gandalf/tests/test_gandalf.py::GandalfTests.test_count_is_rechecked_on_resolution")
        cards[n] = dict(rules=["projects/gandalf/playable.py", "projects/gandalf/effects.py",
                               "projects/gandalf/activations.py", "projects/gandalf/land_pilot.py"],
                        tests=tests)
    (HERE / "pilot_validation.json").write_text(json.dumps(
        dict(status="executable path index", cards=cards), indent=2, ensure_ascii=False)+"\n")

if __name__ == "__main__":
    main()
