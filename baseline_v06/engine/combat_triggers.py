"""Combat-damage triggers for reusable creature and enchantment rules."""
import sim


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_combat_draw_installed',False):return
    H._combat_draw_installed=True
    hit,combat,select,resolve=H.recordhit,H.combat,H.select_attack,H.resolve
    def start(g):
        g._natures_will_targets=set()
        return combat(g)
    def record(g,i,p,damage):
        result=hit(g,i,p,damage)
        if damage<=0:return result
        for name in ('Toski, Bearer of Secrets','Ohran Frostfang'):
            if g.has(name):g.draw(source=name)
        if g.has("Nature's Will"):
            seen=getattr(g,'_natures_will_targets',set())
            if i not in seen:
                seen.add(i);g._natures_will_targets=seen
                for q in g.board:
                    if q['land']:q['tap']=False
                if hasattr(g,'table'):
                    opponent=g.table.players[i+1]
                    opponent.mana=min(opponent.mana,opponent.rocks)
        return result
    def attackers(g,available):
        chosen=select(g,available)
        for p in available:
            if p['n']=='Toski, Bearer of Secrets' and p not in chosen:chosen.append(p)
        return chosen
    def uncounterable(g,name):
        if name!='Toski, Bearer of Secrets':return resolve(g,name)
        old=g.safe;g.safe=True
        try:return resolve(g,name)
        finally:g.safe=old
    H.combat,H.recordhit,H.select_attack,H.resolve=start,record,attackers,uncounterable
