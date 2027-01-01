"""Siege combat policy for the Sarkhan pilot, on the unchanged Lab combat path.

The Lab represents targets as player indices. A selected siege attack retains
its protector index during declaration and responses. At the blockers boundary
it is diverted only if no legal blocker is available. Otherwise it remains a
player attack. This conservative policy avoids allocating a blocker twice.
"""


def strikes(piece, step):
    return "double" in piece.traits or ("first" in piece.traits if step == 0 else "first" not in piece.traits)


def select_attacks(table, attacks):
    """Return (attacker, battle, protector) selections without dealing damage."""
    selected = []
    for battle in [p for p in table.pieces(0) if p.kind == "battle" and
                   table.labels.get(p.uid) == "Invasion of Tarkir"]:
        defender = getattr(battle, "protector", None)
        if defender not in table.live():
            continue
        group = [(a, j) for a, j in attacks if j == defender]
        if not group:
            continue
        # Preserve a winning player attack, including contributions from the
        # other attackers. Public blockers make the estimate conservative.
        total = sum(table.projection(a, []) for a, _ in group)
        blockers = [b for b in table.units(defender) if not b.tapped]
        if not table.damage_prevented(defender) and not blockers and total >= table.players[defender].life:
            table.note("siege_decision", choice="player_lethal", defender=defender)
            continue
        eligible = [a for a, _ in group if not any(table.can_block(a, b) for b in blockers)]
        if not eligible:
            continue
        # Minimise damage diverted from the player while defeating the siege.
        # Dynamic programming avoids enumerating every subset on wide boards.
        # Each state retains the least actual damage for a capped defense sum.
        states = {0: (0, ())}
        for a in eligible:
            amount = max(0, a.power) * (1 + int("double" in a.traits))
            for _, (total, group_so_far) in list(states.items()):
                candidate = (total + amount, group_so_far + (a,))
                key = min(battle.defense, candidate[0])
                prior = states.get(key)
                if prior is None or (candidate[0], len(candidate[1]), tuple(x.uid for x in candidate[1])) < (
                        prior[0], len(prior[1]), tuple(x.uid for x in prior[1])):
                    states[key] = candidate
        if battle.defense not in states:
            continue
        subset = states[battle.defense][1]
        for a in subset:
            selected.append((a, battle, defender))
        table.note("siege_decision", choice="battle", defender=defender,
                   attackers=[a.uid for a in subset], defense=battle.defense)
    return selected


def divert_before_blocks(table, attacks, selected):
    """Recheck after responses; leave attacks on their player if invalid."""
    committed = []
    for a, battle, defender in selected:
        pair = next(((x, j) for x, j in attacks if x is a and j == defender), None)
        if not pair or table.owner(a) != 0 or table.owner(battle) != 0 or defender not in table.live():
            continue
        if any(not b.tapped and table.can_block(a, b) for b in table.units(defender)):
            continue
        attacks.remove(pair)
        committed.append((a, battle, defender))
    return committed


def resolve_damage(table, committed, step):
    """Resolve unblocked battle damage in the appropriate damage step."""
    damage = {}
    for a, battle, defender in committed:
        if table.owner(a) != 0 or table.owner(battle) != 0 or not strikes(a, step):
            continue
        amount = table.combat_damage_amount(a, battle, max(0, a.power))
        if "lifelink" in a.traits and amount:
            table.gain_life(amount, "lifelink")
        damage[battle.uid] = (battle, damage.get(battle.uid, (None, 0))[1] + amount)
        table.note("battle_damage", card="Invasion of Tarkir", amount=amount, step=step)
    for battle, amount in damage.values():
        battle.defense -= amount
        if battle.defense > 0:
            continue
        table.remove(battle, "exile", "siege_defeated", 0)
        if "Invasion of Tarkir" in table.exile:
            table.exile.remove("Invasion of Tarkir")
        # The back face is cast without paying its mana cost. It can be
        # countered; it is not a direct battlefield placement.
        table.note("cast_transformed", card="Invasion of Tarkir")
        table.cast_copies("Defiant Thundermaw")
        countered = table.counter_development(0, "unit")
        table.note("siege_back_cast", countered=bool(countered))
        if countered:
            table.graveyard.append("Invasion of Tarkir")
        else:
            q = table.put("Defiant Thundermaw")
            table.permanent_effects(q, "Defiant Thundermaw")
