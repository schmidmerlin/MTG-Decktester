"""Conserve bodies for an existing go-wide finisher when attacks trade poorly."""

def worthwhile_aggro_attack(table, attacker, blockers, damage, lethal):
    p=table.players[table.owner(attacker)]
    if lethal or p.buff_used:
        return True
    if not blockers:
        return True
    # A blocked creature can survive, kill a valuable blocker, or deal trample damage.
    a=attacker
    incoming=sum(b.power for b in blockers)
    dies=('indestructible' not in a.traits and
          (incoming>=a.tough or any('deathtouch' in b.traits and b.power>0 for b in blockers)))
    if 'first' in a.traits or 'double' in a.traits:
        return True  # Existing combat resolver handles these separately.
    killed=sum(table.value(b) for b in blockers
               if 'indestructible' not in b.traits and
               (a.power>=b.tough or 'deathtouch' in a.traits and a.power>0))
    if not dies:
        return damage>0 or killed>0
    board=table.units(table.owner(a))
    huge=len(board)>=7 or sum(x.power for x in board)>=18
    if huge:
        # A wide board can afford some trades to push the remaining attackers.
        return True
    # Before the finisher, an equal exchange reduces the next buff's board.
    # Allow a valuable trade or substantial trample damage; loosen late.
    preservation=2.0 if len(table.units(table.owner(a)))<=4 else 1.0
    if p.turns>=8 and not p.buff_seen:
        preservation=0.0
    return killed+damage*.75 >= table.value(a)+preservation

def aggro_target_bonus(table, attacker, defender, blockers):
    """Prefer open lanes and attacks where the creature survives."""
    available=[b for b in table.units(defender)
               if not b.tapped and table.can_block(attacker,b)]
    dies=('indestructible' not in attacker.traits and
          (sum(b.power for b in blockers)>=attacker.tough or
           any('deathtouch' in b.traits and b.power>0 for b in blockers)))
    return 2/(1+len(available)) + (1.5 if not dies else 0)
