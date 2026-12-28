"""Reusable rules for the saved random-swap pool."""
from collections import Counter
import re
import common
from common import typ
import sim

SIMIAN="Simian Spirit Guide"
TOWN="Starting Town"
POOL="Reflecting Pool"
SHARDS="Aura Shards"

def install():
    import bridge
    H=bridge.Hero
    if getattr(H,"_saved_pool_installed",False):return
    H._saved_pool_installed=True
    common.cards[SIMIAN]=dict(name=SIMIAN,mana_cost="{2}{R}",cmc=3,
        type_line="Creature — Ape Spirit",power="2",toughness="2",colors=["R"],
        color_identity=["R"],oracle_text="Exile this card from your hand: Add {R}.")
    common.cards[TOWN]=dict(name=TOWN,mana_cost="",cmc=0,type_line="Land — Town",
        colors=[],color_identity=[],oracle_text="This land enters tapped unless it's your first, second, or third turn of the game.\n{T}: Add {C}.\n{T}, Pay 1 life: Add one mana of any color.")
    common.cards[POOL]=dict(name=POOL,mana_cost="",cmc=0,type_line="Land",
        colors=[],color_identity=[],oracle_text="{T}: Add one mana of any type that a land you control could produce.")
    sim.LANDS[TOWN]="WURG"
    sim.LANDS[POOL]="pool"
    bridge.PIPS[SIMIAN]=["2","R"]
    sources,pay,land_options,playland,enter,addperm=H.sources,H.pay,H.land_options,H.playland,H.enter_cre,H.addperm

    def lands(g,p,forcard=None):
        if p["n"]==TOWN:return list("CWUBRG"),"starting_town"
        if p["n"]==POOL:
            colors=set()
            for q in g.board:
                if not q["land"] or q["n"]==POOL:continue
                if q["n"]=="Plaza of Heroes":
                    colors.update("CWUBRG");continue
                if q["n"]==TOWN:
                    colors.update("CWUBRG");continue
                opts,_=land_options(g,q,forcard or "Aragorn, the Uniter")
                for option in opts:colors.update(option)
            return sorted(colors),""
        return land_options(g,p,forcard)
    def drop(g,n):
        result=playland(g,n)
        if n==TOWN and g.turn>3:g.board[-1]["tap"]=True
        return result
    def src(g,n):
        result=sources(g,n)
        if SIMIAN in g.hand and n!=SIMIAN:
            p=dict(id=-992,n=SIMIAN,cre=False,land=False,token=False,tap=False)
            result.append((p,("R",),"simian_guide"))
        return result
    def payment(g,plan):
        sources_used,used=plan[:2]
        guides=sum(sources_used[i][2]=="simian_guide" for i in used)
        life=sum(sources_used[i][0] is not None and sources_used[i][0]["n"]==TOWN
                 and any(c!="C" for c in out) for i,out in used.items())
        result=pay(g,plan)
        for _ in range(guides):
            if SIMIAN in g.hand:g.hand.remove(SIMIAN)
        g.life-=life
        return result
    def shards_trigger(g):
        if not g.has(SHARDS) or not hasattr(g,"table"):return
        t=g.table;t.mirror()
        for _ in g.permanents(SHARDS):
            targets=[x for i in t.live() if i!=0 for x in t.pieces(i)
                     if {"artifact","enchantment"} & getattr(x,"card_types",set())
                     and t.legal(x,"destroy",0)]
            if targets:
                x=max(targets,key=lambda x:t.value(x)+getattr(x,"priority",0))
                t.remove(x,"destroy",SHARDS,0)
    def creature_enter(g,p):
        result=enter(g,p)
        if not g.orb:shards_trigger(g)
        return result
    def permanent_enter(g,n,*args,**kwargs):
        p=addperm(g,n,*args,**kwargs)
        # Creature artifacts are handled by enter_cre, once per entry.
        if not p["cre"] and not p["token"] and "Artifact" in typ(n):
            shards_trigger(g)
        return p
    H.addperm=permanent_enter
    H.sources,H.pay,H.land_options,H.playland,H.enter_cre=src,payment,lands,drop,creature_enter
