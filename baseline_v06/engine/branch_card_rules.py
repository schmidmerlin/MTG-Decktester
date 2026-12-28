"""Shared triggered abilities used by the Spellseeker branch screen."""
def install():
    import bridge
    H=bridge.Hero
    if getattr(H,"_branch_rules_installed",False):return
    H._branch_rules_installed=True
    enter,hit=H.enter_cre,H.recordhit

    def creature_enter(g,p):
        result=enter(g,p)
        if not g.orb and g.effective_power(p)<=2:
            for q in g.permanents("Welcoming Vampire"):
                if q is not p and q.get("vampire_draw_turn")!=g.turn:
                    q["vampire_draw_turn"]=g.turn
                    g.draw(source="Welcoming Vampire")
        return result

    def combat_hit(g,i,p,damage):
        result=hit(g,i,p,damage)
        if damage>0 and getattr(g,"forth_cast",False):g.monarch=True
        return result

    H.enter_cre,H.recordhit=creature_enter,combat_hit
