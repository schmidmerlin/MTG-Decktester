"""Aragorn-specific choices for shared card rules."""
def choose(game, cards):
    import sim
    return max(sorted(cards), key=lambda n: (game.priority(n), -sim.mv(n)), default=None)
