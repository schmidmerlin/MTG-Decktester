"""Aragorn-specific choices for shared card rules."""
def choose(game, cards):
    import sim
    return max(sorted(cards), key=lambda n: (game.priority(n), -sim.mv(n)), default=None)


def gamble_candidates(game):
    """Aragorn prefers nonlands after reaching four lands."""
    import sim
    return [n for n in game.lib if not sim.landopt(n) or
            sum(p["land"] for p in game.board) < 4]


def choose_sacrifice(game, options):
    """Prefer untapped, expendable permanents for additional costs."""
    import sim
    return min(options, key=lambda p: (
        p["tap"], game.effective_power(p) if p["cre"] else 0))
