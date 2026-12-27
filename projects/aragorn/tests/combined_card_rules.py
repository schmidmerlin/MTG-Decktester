"""Compatibility adapter for expanded search and wipe mechanics."""
import sim
from top_spell_tutor_rules import TOP, TUTORS, green_creature, resolve_tutor as shared_tutor
from expanded_search_rules import install as shared_install, farewell as shared_farewell, rift as shared_rift
from aragorn_policy import (choose, gamble_candidates, choose_sacrifice, combined_priority,
                            farewell_modes, rift_target)


def resolve_tutor(game, name):
    return shared_tutor(game, name, choose, gamble_candidates)


def farewell(game):
    return shared_farewell(game, farewell_modes)


def rift(game, overloaded=False):
    return shared_rift(game, overloaded, rift_target)


def install():
    return shared_install(choose, gamble_candidates, choose_sacrifice, combined_priority,
                          farewell_modes, rift_target)
