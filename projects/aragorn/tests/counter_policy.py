"""Compatibility adapter for Aragorn counter choices."""
from counter_rules import legal_counters, extra_counter
import aragorn_policy


def install():
    from counter_rules import install as install_shared
    install_shared(aragorn_policy)
