"""Generic cost reductions for the submitted list."""
from .rules import COMMANDER


def reduction(card_name, type_line, colors, permanents, *, creature_count=0,
              opponent_artifacts=(), chosen_types=None):
    """Return the generic reduction before payment. Permanents are names.

    chosen_types records the type selected for each relevant permanent.
    The host must pass current copiable types and colors.
    """
    chosen_types = chosen_types or {}
    types = set(type_line.replace("—", " ").split())
    total = 0
    for name in permanents:
        if name == COMMANDER and "Dragon" in types:
            total += 1
        elif name == "Dragonlord's Servant" and "Dragon" in types:
            total += 1
        elif name == "Dragonspeaker Shaman" and "Dragon" in types:
            total += 2
        elif name == "Ruby Medallion" and "R" in colors:
            total += 1
        elif name == "The Fire Crystal" and "R" in colors:
            total += 1
        elif name in ("Herald's Horn", "Urza's Incubator") and "Creature" in types:
            if chosen_types.get(name) in types:
                total += 1 if name == "Herald's Horn" else 2
    if card_name == "Blasphemous Act":
        total += creature_count
    if card_name == "Cavern-Hoard Dragon":
        total += max(opponent_artifacts, default=0)
    return total
