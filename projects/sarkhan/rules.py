"""Sarkhan rules for the Lab host. Host integration and full-deck approval remain pending."""
from dataclasses import dataclass

COMMANDER = "Sarkhan, Soul Aflame"


def dragon_reduction(type_line, *, sarkhan_present):
    """Generic mana reduction only. Apply before adding commander tax."""
    return int(sarkhan_present and "Dragon" in type_line.replace("—", " ").split())


@dataclass(frozen=True)
class CopySnapshot:
    name: str
    power: int
    toughness: int
    traits: tuple
    types: frozenset


def snapshot(piece, name):
    # The host must supply copiable base characteristics before modifiers.
    return CopySnapshot(name, piece.base_power, piece.base_tough,
                        tuple(piece.base_traits), frozenset(piece.card_types))


def apply_sarkhan_copy(source, copied):
    """Change copiable characteristics without creating a permanent or ETB."""
    old_power, old_tough = source.base_power, source.base_tough
    source.power += copied.power - old_power
    source.tough += copied.toughness - old_tough
    source.base_power, source.base_tough = copied.power, copied.toughness
    source.base_traits = copied.traits
    source.traits = copied.traits
    source.card_types = set(copied.types)
    source.copy_name = COMMANDER
    source.copied_from = copied.name


def restore_sarkhan(source, original):
    apply_sarkhan_copy(source, original)
    del source.copy_name
    del source.copied_from
