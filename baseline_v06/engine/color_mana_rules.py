"""Permanent colours, Faeburrow Elder and Katilda's counter ability."""
import sim

ELDER='Faeburrow Elder'
KATILDA='Katilda, Dawnhart Prime'


def permanent_colors(p):
    if p['land']:return set()
    if p['token']:
        return set({'human':'W','soldier':'W','knight':'RW','warrior':'R',
                    'twotone':'GW','golem':'RW','zombie':'B'}.get(p['token'],''))
    return set(sim.spellcols(p['n']))


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_color_mana_installed',False):return
    H._color_mana_installed=True
    sources,power,tough,extra,priority=H.sources,H.effective_power,H.effective_toughness,H.extra_actions,H.priority
    def colors(g):
        return set().union(*(permanent_colors(p) for p in g.board))
    def src(g,n):
        result=sources(g,n)
        for p in g.permanents(ELDER):
            if p['tap'] or not g.ready(p):continue
            opts=''.join(sorted(colors(g)))
            if opts:
                choices=[opts]
                if g.has('Kinnan, Bonder Prodigy'):choices += [opts+c for c in opts]
                result.append((p,tuple(choices),'elder'))
        return result
    def modifier(g,p):
        return len(colors(g)) if p['n']==ELDER and not g.orb and not g.has('Humility') else 0
    def pw(g,p):return power(g,p)+modifier(g,p)
    def tg(g,p):return tough(g,p)+modifier(g,p)
    def actions(g):
        if not g.orb:
            for p in g.permanents(KATILDA):
                if p['tap'] or not g.ready(p) or len(g.creatures())<3:continue
                plan=g.paycost((4,['G','W'],[]),[p['id']])
                if plan:
                    g.pay(plan);p['tap']=True
                    for q in g.creatures():q['counters']+=1
                    return True
        return extra(g)
    def pri(g,n):
        if n==ELDER:return 10 if g.turn<=4 else 6
        return priority(g,n)
    H.sources,H.effective_power,H.effective_toughness,H.extra_actions,H.priority=src,pw,tg,actions,pri
