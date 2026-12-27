"""Apply Humility to creature abilities used by the pilot."""


def install():
    import bridge,b3,b4
    H=bridge.Hero
    if getattr(H,'_humility_installed',False):return
    H._humility_installed=True
    enter,sources=H.enter_cre,H.sources
    def entering(g,p):
        if not g.has('Humility'):return enter(g,p)
        old=g.orb;g.orb=True
        try:return enter(g,p)
        finally:g.orb=old
    def src(g,n):
        result=sources(g,n)
        if g.has('Humility'):
            result=[z for z in result if not z[0] or not z[0]['cre']]
        return result
    def limit(start):
        def wrapped(t,i):
            before=t.players[i].extra_draws
            result=start(t,i)
            if i and t.g.has('Narset, Parter of Veils'):
                t.players[i].extra_draws=before
            return result
        return wrapped
    H.enter_cre,H.sources=entering,src
    b3.Table.start=limit(b3.Table.start)
    b4.High.start=limit(b4.High.start)
