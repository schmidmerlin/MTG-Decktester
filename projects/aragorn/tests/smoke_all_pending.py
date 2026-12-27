"""Diagnostic only. Inject each pending card and mana into a quick B4 game.

The fixture checks execution, not rules equivalence. Reactive cards are
exercised against a synthetic counter window.
"""
import json
import run_combined_exploratory as r
import sim

def main():
    original=r.engine.common.Four.__init__
    target=None
    triggered=False
    def setup(t,*args,**kwargs):
        nonlocal triggered
        original(t,*args,**kwargs)
        g=t.g
        if target in g.lib:g.lib.remove(target);g.hand.append(target)
        for n in list(g.hand):
            if n!=target and n!="Arcane Denial":
                g.hand.remove(n);g.lib.append(n)
        for n in [n for n in g.lib if sim.land(n) and n not in sim.FETCH][:9]:
            g.lib.remove(n);g.playland(n)
        if target in ("Force of Will","Mana Drain"):
            if target=="Force of Will":
                blue=next((n for n in g.lib if "U" in sim.spellcols(n) and not sim.landopt(n)),None)
                if blue:g.lib.remove(blue);g.hand.append(blue)
            triggered=bool(g.react(["Swan Song"]))
        if target=="Glacial Chasm" and target in g.hand:
            g.hand.remove(target);g.playland(target);triggered=True
        if target=="March of Otherworldly Light":
            x=t.add(1,"unit",2,2)
            t.spot(x)
            triggered=target not in g.hand
        if target=="Boros Charm":
            q=g.token()
            opts=g.options("wipe",[q],True)
            if target in opts:
                name,_=g.defend([q],opts,0)
                triggered=name==target
        if target=="Lion's Eye Diamond":
            plan=g.payment(target)
            if plan:g.cast(target,plan);triggered=True
    r.engine.common.Four.__init__=setup
    results=[]
    try:
        for target in r.pool_names():
            triggered=False
            old=next(x for x in r.engine.original_main if r.is_land(x)==r.is_land(target))
            x=r.engine.task(("B4",dict(id=0,removed=[old],added=[target]),12000))
            played=triggered or bool(x.get("records",{}).get(target,{}).get("played"))
            results.append(dict(card=target,outcome=x["outcome"],exercised=played,error=x.get("error")))
    finally:
        r.engine.common.Four.__init__=original
    print(json.dumps(dict(status="diagnostic_only",results=results),indent=2))
    if any(x["outcome"]=="error" or not x["exercised"] for x in results):
        raise SystemExit(1)

if __name__=="__main__":main()
