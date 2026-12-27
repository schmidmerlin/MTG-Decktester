"""Persistent Skullclamp attachment and death triggers."""


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_clamp_rules_installed',False):return
    H._clamp_rules_installed=True
    previous=H.extra_actions
    def died(g,p):
        if p['id']==getattr(g,'clamp_id',None):
            g.clamp_id=None
            if g.has('Skullclamp'):g.draw(2,source='Skullclamp')
    def extra(g):
        if g.has('Skullclamp') and not g.combat_done:
            choices=[p for p in g.creatures() if not g.shroud(p) and
                     p['id']!=getattr(g,'clamp_id',None)]
            if choices:
                target=min(choices,key=lambda p:(not p['token'],g.effective_toughness(p),g.effective_power(p)))
                current=next((p for p in g.creatures() if p['id']==getattr(g,'clamp_id',None)),None)
                if current is None or target['token'] and not current['token']:
                    plan=g.paycost((1,[],[]))
                    if plan:
                        g.pay(plan);g.clamp_id=target['id']
                        if g.effective_toughness(target)<=0:
                            g.board.remove(target)
                            if not target['token'] and target['n']!=__import__('sim').cmd:
                                g.grave.append(target['n'])
                            died(g,target)
                        return True
        return previous(g)
    H.creature_died,H.extra_actions=died,extra
