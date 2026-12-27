"""Reusable triggers for casting multicolored spells."""
import sim


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_multicolor_installed',False):return
    H._multicolor_installed=True
    previous=H.cast_triggers
    def triggers(g,name):
        result=previous(g,name)
        if len(set(sim.spellcols(name)))>=2:
            for _ in g.permanents('Hero of Precinct One') if g.has('Hero of Precinct One') else ():
                g.token('human')
            for _ in g.permanents('General Ferrous Rokiric') if g.has('General Ferrous Rokiric') else ():
                g.token('golem')
        return result
    H.cast_triggers=triggers
