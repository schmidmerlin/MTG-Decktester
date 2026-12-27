"""Finale of Devastation, including graveyard access and its X=10 effect."""
import sim


def install(choose):
    H=__import__('bridge').Hero
    if getattr(H,'_finale_installed',False):return
    H._finale_installed=True
    previous=sim.Game.resolve
    def resolve(g,name):
        if name!='Finale of Devastation':return previous(g,name)
        x=g.current_x
        library=[n for n in g.lib if sim.iscre(n) and sim.mv(n)<=x]
        grave=[n for n in g.grave if sim.iscre(n) and sim.mv(n)<=x]
        target=choose(g,library+grave) if library or grave else None
        if target is not None:
            if target not in library and target not in grave:
                raise ValueError('Illegal Finale target')
            if target in grave:
                g.grave.remove(target);g.origin(target,'return')
            else:
                g.lib.remove(target);g.origin(target,'direct')
        g.r.shuffle(g.lib)
        if target is not None and not g.has('Containment Priest'):
            g.enter_cre(g.addperm(target))
        if x>=10:
            for p in g.creatures():
                p['buff']+=x;p['haste']=True;g.fx[p['id']]=x
        g.grave.append(name)
    sim.Game.resolve=resolve
