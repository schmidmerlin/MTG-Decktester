"""Additional-cost creature tutors. Pilot supplies the choice policy."""
import sim

SPELLS = {"Neoform": 1, "Eldritch Evolution": 2}


def creature_value(permanent):
    return 0 if permanent['token'] else sim.mv(permanent['n'])


def targets(game, name, sacrificed_value):
    maximum=sacrificed_value+SPELLS[name]
    return [n for n in game.lib if sim.iscre(n) and
            (sim.mv(n)==maximum if name=='Neoform' else sim.mv(n)<=maximum)]


def install(choose):
    import bridge
    H=bridge.Hero
    if getattr(H,'_sac_tutors_installed',False):return
    H._sac_tutors_installed=True
    old_cast,old_resolve,old_priority=H.cast,sim.Game.resolve,H.priority

    def priority(g,n):
        if n in SPELLS:
            return 7 if g.creatures() else -100
        return old_priority(g,n)

    def cast(g,n,plan):
        if n in SPELLS:
            options=g.creatures()
            if not options:raise ValueError('Missing sacrifice for '+n)
            # Prefer an expendable creature which has a legal search target.
            def score(p):
                return (not bool(targets(g,n,creature_value(p))),
                        p['n']==sim.cmd,not bool(p['token']),g.effective_power(p))
            sacrifice=min(options,key=score)
            g.pay(plan)
            g._sac_tutor_value=creature_value(sacrifice)
            g.board.remove(sacrifice)
            if hasattr(g,'creature_died'):g.creature_died(sacrifice)
            if not sacrifice['token'] and sacrifice['n']!=sim.cmd:g.grave.append(sacrifice['n'])
            plan=([],{},g.pool[:],[])
        return old_cast(g,n,plan)

    def resolve(g,n):
        if n not in SPELLS:return old_resolve(g,n)
        value=getattr(g,'_sac_tutor_value',None)
        if value is None:raise ValueError('Missing additional cost for '+n)
        choices=targets(g,n,value)
        target=choose(g,choices) if choices else None
        if target is not None:
            if target not in choices:raise ValueError('Illegal tutor target')
            g.lib.remove(target)
        g.r.shuffle(g.lib)
        if target is not None and not g.has('Containment Priest'):
            if hasattr(g,'origin'):g.origin(target,'direct')
            p=g.addperm(target)
            if n=='Neoform':p['counters']+=1
            g.enter_cre(p)
        if n=='Eldritch Evolution':
            if hasattr(g,'exiled'):g.exiled.append(n)
        else:g.grave.append(n)
        g._sac_tutor_value=None

    H.priority,H.cast,sim.Game.resolve=priority,cast,resolve
