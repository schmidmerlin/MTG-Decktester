"""Additional rules for the combined exploratory pilot."""
import sim

TOP = {"Enlightened Tutor": lambda n: "Artifact" in sim.typ(n) or "Enchantment" in sim.typ(n),
       "Mystical Tutor": lambda n: "Instant" in sim.typ(n) or "Sorcery" in sim.typ(n),
       "Worldly Tutor": sim.iscre}
TUTORS = set(TOP) | {"Gamble", "Natural Order", "Crop Rotation"}


def choose(g, names):
    if not names:
        return None
    return max(sorted(names), key=lambda n: (g.priority(n), -sim.mv(n)))


def green_creature(p):
    if p['token']:
        return p['token'] in ('twotone',)
    return 'G' in sim.spellcols(p['n'])


def resolve_tutor(g, n):
    if n in TOP:
        target = choose(g, [x for x in g.lib if TOP[n](x)])
    elif n == "Gamble":
        target = choose(g, [x for x in g.lib if not sim.landopt(x) or sum(p['land'] for p in g.board) < 4])
        if target is None:
            target = choose(g, g.lib)
    elif n == "Natural Order":
        target = choose(g, [x for x in g.lib if sim.iscre(x) and 'G' in sim.spellcols(x)])
    else:
        target = choose(g, [x for x in g.lib if sim.land(x) and x not in sim.FETCH])
    if target is not None:
        g.lib.remove(target)
    g.r.shuffle(g.lib)
    if target is not None:
        g.logx['tutor'][n]+=1
        if n in TOP:
            g.lib.append(target)
        elif n == "Gamble":
            g.access(target, "tutor")
            g.hand.append(target)
            x = g.r.choice(g.hand)
            g.hand.remove(x)
            g.grave.append(x)
        elif n == "Natural Order":
            if not g.has("Containment Priest"):
                if hasattr(g, "origin"): g.origin(target, "direct")
                g.enter_cre(g.addperm(target))
        else:
            g.playland(target)
            g.board[-1]['ramp'] = n
    return True


def farewell(g):
    t = g.table
    t.mirror()
    pieces = list(t.pieces())
    # Choose modes by visible battlefield impact; graveyard exile has no
    # benefit in the abstract opponent model unless a graveyard line exists.
    modes = []
    for typ in ("artifact", "creature", "enchantment"):
        targets = [x for x in pieces if typ in x.card_types]
        gain = sum((1 if t.owner(x) else -1) * max(1, t.value(x)) for x in targets)
        if gain >= 3:
            modes.append(typ)
    if not modes:
        modes = ["creature"]
    for x in pieces:
        if set(modes) & set(x.card_types):
            t.remove(x, "exile", "own_wipe" if t.owner(x) == 0 else "enemy_wipe", 0)
    t.note("pilot_farewell", modes=modes)


def rift(g, overloaded=False):
    t = g.table
    t.mirror()
    targets = [x for x in t.pieces() if t.owner(x) != 0 and
               "land" not in x.card_types and (overloaded or t.legal(x, "bounce", 0))]
    if not overloaded:
        targets = [max(targets, key=t.value)] if targets else []
        if targets and not t.targeted(0, targets[0], "bounce"):
            return
    else:
        for x in targets:
            t.remove(x, "bounce", "enemy_wipe", 0)
    t.note("pilot_rift", overload=overloaded)


def install():
    import bridge
    old = sim.Game.resolve
    old_priority = bridge.Hero.priority
    old_cast = bridge.Hero.cast
    old_extra = bridge.Hero.extra_actions
    old_cost = bridge.Hero.cost_for
    def priority(g, n):
        if n == "Seedborn Muse":
            return 9 if len(g.board) >= 3 else 6
        if n == "Survival of the Fittest":
            return 8 if sum(sim.iscre(x) for x in g.hand) >= 2 else 4
        if n in ("Farewell", "Cyclonic Rift"):
            return 8 if any(p.alive for p in g.table.players[1:]) else -100
        if n in TUTORS:
            if n == "Natural Order" and not any(green_creature(p) for p in g.creatures()):
                return -100
            if n == "Crop Rotation" and not any(p["land"] for p in g.board):
                return -100
            return 7
        return old_priority(g, n)
    def cost(g, n, x=0):
        if n == "Cyclonic Rift" and getattr(g, "_rift_overload", False):
            return 6, ["U"], []
        return old_cost(g, n, x)
    old_payment = bridge.Hero.payment
    def payment(g, n, x=0):
        if n != "Cyclonic Rift":
            return old_payment(g, n, x)
        # Prefer the overloaded mode only when there are multiple targets.
        t = getattr(g, "table", None)
        multi = t and sum(len(t.players[i].board) for i in range(1, 4) if t.players[i].alive) >= 2
        g._rift_overload = bool(multi)
        try:
            plan = old_payment(g, n, x)
            if plan is None and multi:
                g._rift_overload = False
                plan = old_payment(g, n, x)
            g._rift_plan = plan if g._rift_overload else None
            return plan
        finally:
            g._rift_overload = False
    def cast(g, n, plan):
        if n == "Cyclonic Rift":
            # The mana spent distinguishes the alternative cost.
            g._rift_cast_overload = plan is getattr(g, "_rift_plan", None)
        if n in ("Natural Order", "Crop Rotation"):
            options = [p for p in g.board if (p["land"] if n == "Crop Rotation" else
                       p["cre"] and green_creature(p))]
            if not options:
                raise ValueError("Missing additional cost for " + n)
            q = min(options, key=lambda p: (p["tap"], g.effective_power(p) if p["cre"] else 0))
            # Mana is produced before sacrificing the permanent.
            g.pay(plan)
            src = []
            plan = (src, {}, g.pool[:], [])
            g.board.remove(q)
            if not q["token"] and q['n']!=sim.cmd:
                g.grave.append(q["n"])
        return old_cast(g, n, plan)
    def resolve(g, n):
        if n == "Farewell":
            farewell(g)
            return
        if n == "Cyclonic Rift":
            rift(g, getattr(g, "_rift_cast_overload", False))
            return
        return resolve_tutor(g, n) if n in TUTORS else old(g, n)
    def extra(g):
        if g.has("Survival of the Fittest"):
            cards = [n for n in g.hand if sim.iscre(n)]
            targets = [n for n in g.lib if sim.iscre(n)]
            if cards and targets:
                discard = min(cards, key=g.bottom_score)
                target = choose(g, targets)
                if g.priority(target) > g.priority(discard) + 2:
                    plan = g.paycost((0, ["G"], []))
                    if plan and discard=="Elvish Spirit Guide" and any(plan[0][i][2]=="spirit_guide" for i in plan[1]):
                        alternatives=[n for n in cards if n!=discard]
                        if not alternatives:return old_extra(g)
                        discard=min(alternatives,key=g.bottom_score)
                    if plan:
                        g.pay(plan)
                        g.hand.remove(discard)
                        g.grave.append(discard)
                        g.lib.remove(target)
                        g.r.shuffle(g.lib)
                        g.access(target, "tutor")
                        g.hand.append(target)
                        return True
        return old_extra(g)
    import b3, b4
    def untap_on_opponent(start):
        def wrapped(t, i):
            if t.players[0].alive and t.g.has("Seedborn Muse"):
                for p in t.g.board:
                    p["tap"] = False
            return start(t, i)
        return wrapped
    b3.Table.start = untap_on_opponent(b3.Table.start)
    b4.High.start = untap_on_opponent(b4.High.start)
    bridge.Hero.extra_actions = extra
    sim.Game.resolve = resolve
    bridge.Hero.priority = priority
    bridge.Hero.cast = cast
    bridge.Hero.cost_for = cost
    bridge.Hero.payment = payment
