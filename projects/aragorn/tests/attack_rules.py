"""Combat and end-step triggers for the expanded Aragorn pool."""
from collections import Counter
import sim
from color_mana_rules import permanent_colors


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_attack_pool_installed',False):return
    H._attack_pool_installed=True
    attack,combat,hit,enter,hero,sources=H.attacking,H.combat,H.recordhit,H.enter_cre,H.hero,H.sources
    def entering(g,p):
        result=enter(g,p)
        if g.orb or g.has('Humility'):return result
        if p['n']!='Faramir, Steward of Gondor' and not p['token'] and not p['land']:
            if 'Legendary' in sim.typ(p['n']) and sim.mv(p['n'])>=4 and g.has('Faramir, Steward of Gondor'):
                g.monarch=True
        return result
    def attackers(g,a):
        if not g.orb and not g.has('Humility'):
            original=a[:]
            heroes=[p for p in original if p['n']=='Hero of Bladehold']
            for p in heroes:
                for _ in range(2):
                    q=g.token('soldier');q['tap']=True;a.append(q)
                for q in a:
                    if q is not p:q['buff']+=1
            for p in original:
                n=p['n']
                if n=='Aurelia, the Warleader':g._aurelia_attacked=True
                elif n=='Myrel, Shield of Argive':
                    count=1+sum(q is not p and (q['token'] in ('soldier','artifact_soldier') or
                         not q['token'] and 'Soldier' in sim.typ(q['n'])) for q in g.creatures())
                    for _ in range(count):g.token('artifact_soldier')
                elif n=='Ruby, Daring Tracker' and any(g.effective_power(q)>=4 for q in g.creatures()):
                    p['buff']+=2
        return attack(g,a)
    def combats(g):
        g._aurelia_attacked=False
        result=combat(g)
        if g._aurelia_attacked and g.live() and not g.endcheck():
            for p in g.creatures():p['tap']=False
            g._aurelia_attacked=False
            combat(g)
        return result
    def hits(g,i,p,d):
        result=hit(g,i,p,d)
        if p['n']=='Neheb, Dreadhorde Champion' and d>0 and not g.orb:
            discard=sorted(g.hand,key=g.bottom_score)[:min(3,len(g.hand))]
            if discard:
                for n in discard:g.hand.remove(n);g.grave.append(n)
                g.draw(len(discard),source='Neheb, Dreadhorde Champion')
                g.pool.extend('R'*len(discard));g.floats.extend(Counter() for _ in discard)
        return result
    def turn(g,t,e):
        result=hero(g,t,e)
        if g.monarch and g.has('Faramir, Steward of Gondor') and not g.orb and not g.endcheck():
            g.token('human');g.token('human')
        return result
    def src(g,n):
        out=sources(g,n)
        for p in g.permanents('Ruby, Daring Tracker'):
            if not g.orb and not p['tap'] and g.ready(p):
                opts=list('RG')
                if g.has('Kinnan, Bonder Prodigy'):opts += [a+b for a in 'RG' for b in 'RG']
                out.append((p,tuple(opts),'ruby'))
        return out
    H.enter_cre,H.attacking,H.combat,H.recordhit,H.hero,H.sources=entering,attackers,combats,hits,turn,src
