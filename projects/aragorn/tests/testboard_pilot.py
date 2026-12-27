"""Compatibility adapter for the Aragorn testboard pilot."""
from testboard_rules import *
import aragorn_policy


def install():
    from testboard_rules import install as install_shared
    install_shared(aragorn_policy)
