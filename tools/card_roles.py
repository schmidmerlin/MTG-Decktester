"""Small, overlapping functional tags for the Aragorn prototype.

Deck-specific annotations are deliberately separate from the engine. Roles describe
potential functions, not whether an ability is currently available.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "baseline_v06" / "engine"))
sys.path.insert(0, str(ROOT / "projects" / "aragorn" / "tests"))
import run_package_discovery  # Load the same card metadata as the sampled pilot.
import common

# Child tags imply their parent. A card may belong to several roles.
PARENTS = {
    "mana_creature": "ramp", "mana_artifact": "ramp", "mana_engine": "ramp",
    "draw": "advantage", "tutor": "advantage",
    "stack_bounce": "interaction", "counter": "interaction", "removal": "interaction", "protection": "interaction",
    "stax_piece": "stax", "tokens": "combat", "finisher": "combat",
    "combat_payoff": "combat", "untap": "engine", "trigger_engine": "engine",
}
# Deck-specific annotations live with the deck project.
sys.path.insert(0, str(ROOT / "projects" / "aragorn"))
from role_tags import GROUPS, MANA, KEY


def deck_names():
    path = ROOT / "projects" / "aragorn" / "deck.txt"
    names = [line[2:].strip() for line in path.read_text().split("[Testboard]")[0].splitlines() if line.startswith("1 ")]
    if len(names) != 100 or len(set(names)) != 100:
        raise ValueError("Expected 100 distinct deck cards")
    return names


def build_registry():
    names = deck_names()
    children = {name: set() for name in names}
    for tag, members in GROUPS.items():
        for name in members.split("|"):
            if name not in children:
                raise ValueError("Unknown card: " + name)
            children[name].add(tag)
    if set(MANA) != {name for name in names if "mana_creature" in children[name]}:
        raise ValueError("Mana creature annotations incomplete")
    result = {}
    for name in names:
        tags = children[name] | {PARENTS[t] for t in children[name]}
        type_line = common.typ(name)
        types = [t for t in ("Creature", "Land", "Artifact", "Enchantment", "Instant", "Sorcery", "Planeswalker", "Battle") if t in type_line.split(" — ")[0].split()]
        mv = common.mv(name)
        result[name] = dict(mana_value=mv, types=types,
                            curve="early" if mv <= 2 else "mid" if mv <= 4 else "late",
                            tags=sorted(tags), key=name in KEY,
                            mana_output=MANA.get(name))
    return result
