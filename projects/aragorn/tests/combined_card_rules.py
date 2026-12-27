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


def install():
    import bridge
    old = sim.Game.resolve
    old_priority = bridge.Hero.priority
    old_cast = bridge.Hero.cast
    def priority(g, n):
        if n in TUTORS:
            if n == "Natural Order" and not any("G" in sim.spellcols(p["n"]) for p in g.creatures() if not p["token"]):
                return -100
            if n == "Crop Rotation" and not any(p["land"] for p in g.board):
                return -100
            return 7
        return old_priority(g, n)
    def cast(g, n, plan):
        if n in ("Natural Order", "Crop Rotation"):
            options = [p for p in g.board if (p["land"] if n == "Crop Rotation" else
                       p["cre"] and not p["token"] and "G" in sim.spellcols(p["n"]))]
            if not options:
                raise ValueError("Missing additional cost for " + n)
            q = min(options, key=lambda p: (p["tap"], g.effective_power(p) if p["cre"] else 0))
            # Mana is produced before sacrificing the permanent.
            g.pay(plan)
            src = []
            plan = (src, {}, g.pool[:], [])
            g.board.remove(q)
            if not q["token"]:
                g.grave.append(q["n"])
        return old_cast(g, n, plan)
    def resolve(g, n):
        return resolve_tutor(g, n) if n in TUTORS else old(g, n)
    sim.Game.resolve = resolve
    bridge.Hero.priority = priority
    bridge.Hero.cast = cast
