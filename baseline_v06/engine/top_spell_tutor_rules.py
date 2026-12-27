"""Reusable tutor resolution for the simulation model.

Choice and Gamble filtering are supplied by the deck policy.
"""
import sim

TOP = {"Enlightened Tutor": lambda n: "Artifact" in sim.typ(n) or "Enchantment" in sim.typ(n),
       "Mystical Tutor": lambda n: "Instant" in sim.typ(n) or "Sorcery" in sim.typ(n),
       "Worldly Tutor": sim.iscre}
TUTORS = set(TOP) | {"Gamble", "Natural Order", "Crop Rotation"}


def green_creature(p):
    if p['token']:
        return p['token'] in ('twotone',)
    return 'G' in sim.spellcols(p['n'])


def resolve_tutor(g, n, choose, gamble_candidates):
    if n not in TUTORS:
        raise ValueError("Unsupported tutor: " + n)
    if n in TOP:
        target = choose(g, [x for x in g.lib if TOP[n](x)])
    elif n == "Gamble":
        target = choose(g, gamble_candidates(g))
        if target is None:
            target = choose(g, g.lib)
    elif n == "Natural Order":
        target = choose(g, [x for x in g.lib if sim.iscre(x) and 'G' in sim.spellcols(x)])
    else:
        target = choose(g, [x for x in g.lib if sim.land(x) and x not in sim.FETCH])
    if target is not None:
        if target not in g.lib:
            raise ValueError("Tutor policy selected a card outside the library")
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

