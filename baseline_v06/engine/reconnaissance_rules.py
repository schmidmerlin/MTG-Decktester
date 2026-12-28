"""Combat support for Reconnaissance in the abstract combat model."""


def available(g, p):
    return (g.has('Reconnaissance') and p in g.board and p['cre'] and
            p['id'] in getattr(g, '_recon_attackers', ()))


def withdraw_at_block(g, p, blocker, damage, opponent):
    """After a modeled block, before damage. The blocker remains in combat.

    The pilot decides using visible information. Return True only if the
    creature has been removed from combat. The caller reverses its provisional
    damage allocation. No opponent decision or future random roll is inspected.
    """
    if not available(g, p) or not getattr(g, 'recon_enabled', True):
        return False
    choose = getattr(g, 'recon_choose_withdrawal', None)
    if choose is None or not choose(p, blocker, damage, opponent):
        return False
    p['tap'] = False
    g._recon_attackers.discard(p['id'])
    g.recon_metrics['withdrawals'] += 1
    return True
