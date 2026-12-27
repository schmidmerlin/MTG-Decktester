"""Reusable creature tutor and graveyard-return effects.

The caller supplies a pilot choice function. This module does not decide
which cards a particular deck should prioritise.
"""
def search_to_hand(game, predicate, choose, source):
    choices = [n for n in game.lib if predicate(n)]
    target = choose(game, choices) if choices else None
    if target is not None and target not in choices:
        raise ValueError("Illegal search choice")
    if target is not None:
        game.lib.remove(target)
    game.r.shuffle(game.lib)
    if target is not None:
        game.access(target, "tutor")
        game.hand.append(target)
        game.logx['tutor'][source] += 1
    return target


def return_from_grave(game, choose):
    choices = list(game.grave)
    target = choose(game, choices) if choices else None
    if target is not None:
        if target not in choices:
            raise ValueError("Illegal graveyard choice")
        game.grave.remove(target)
        game.access(target, "return")
        game.hand.append(target)
    return target


def spellseeker_eligible(name):
    import sim
    return ('Instant' in sim.typ(name) or 'Sorcery' in sim.typ(name)) and sim.mv(name) <= 2


def install(choose):
    import bridge
    import sim
    H = bridge.Hero
    if getattr(H, "_creature_tutor_rules_installed", False):
        return
    H._creature_tutor_rules_installed = True
    old_enter = H.enter_cre
    def enter(game, permanent):
        result = old_enter(game, permanent)
        if game.orb:
            return result
        name = permanent['n']
        if name == 'Spellseeker':
            search_to_hand(game, spellseeker_eligible, choose, name)
        elif name == 'Eternal Witness':
            return_from_grave(game, choose)
        return result
    H.enter_cre = enter
