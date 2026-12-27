"""Additional pilot rules for the combined pool.

The opponent model has abstract hands and libraries. Decisions involving
opponent choices use visible board value and the documented model estimates.
"""
from collections import Counter
import sim

TUTORS = {"Intuition", "Gifts Ungiven"}
ROCKS = {"Grim Monolith", "Mana Vault"}
LANDS = {"Field of the Dead", "Glacial Chasm", "The Tabernacle at Pendrell Vale"}
SPELLS = TUTORS | {"Jeska's Will"}


def choose(g, names):
    return max(sorted(names), key=lambda n: (g.priority(n), -sim.mv(n)), default=None)


def install():
    import bridge
    H = bridge.Hero
    if getattr(H, "_combined_extended_installed", False):
        return
    H._combined_extended_installed = True
    priority, resolve, cast = H.priority, H.resolve, H.cast
    sources, pay, hero = H.sources, H.pay, H.hero
    enter, extra = H.enter_cre, H.extra_actions
    power, tough, cost = H.effective_power, H.effective_toughness, H.cost_for
    has = H.has
    react, enemycast = H.react, H.enemycast
    landopts, playland = H.land_options, H.playland
    options = H.options
    sim.LANDS.update({"Field of the Dead": "C", "Glacial Chasm": "",
                      "The Tabernacle at Pendrell Vale": "C"})
    sim.TAPPED.add("Field of the Dead")

    def has_abilities(g,n):
        if n != "Humility" and has(g,"Humility"):
            if n != sim.cmd or getattr(g,"_ability_lookup",False):
                if any(p["n"]==n and p["cre"] for p in g.board):
                    return False
        return has(g,n)

    def pri(g, n):
        if n in LANDS:
            return -100
        if n in ROCKS:
            return 10 if g.turn <= 4 else 6
        if n in SPELLS:
            return 7 if n != "Jeska's Will" or g.turn >= 3 else 4
        if n in {"Humility", "Smothering Tithe", "Rhystic Study", "Underworld Breach",
                 "Grand Arbiter Augustin IV", "Displacer Kitten", "Narset, Parter of Veils"}:
            return 8 if n != "Humility" else 4
        if n == "Sylvan Primordial":
            return 7 if any(g.table.players[i].board for i in range(1,4)) else 3
        if n == "Thassa's Oracle":
            return 10 if len(g.lib) <= 2 else 3
        if n == "Lion's Eye Diamond":
            return 5 if len(g.hand)<=2 or g.has("Underworld Breach") else -100
        return priority(g, n)

    def cr(g, n, x=0):
        a,b,c = cost(g,n,x)
        if g.has("Grand Arbiter Augustin IV"):
            a = max(0, a - int("W" in sim.spellcols(n)) - int("U" in sim.spellcols(n)))
        return a,b,c

    def src(g,n):
        out = sources(g,n)
        # Legacy FullRamp already models the two colorless rocks.
        out = [z for z in out if z[0]["n"] != "Lion's Eye Diamond"]
        for i in range(getattr(g, "_treasures", 0)):
            out.append((dict(n="@treasure", land=False, cre=False, tap=False, id=-1000-i),
                        tuple("WURGC"), "treasure"))
        return out

    def payment(g, plan):
        srcs, used = plan[:2]
        count = sum(srcs[i][2] == "treasure" for i in used)
        pay(g,plan)
        g._treasures = max(0, getattr(g, "_treasures", 0)-count)

    def treasure(g):
        g._treasures = getattr(g, "_treasures", 0)+1

    def en(g,n):
        if has(g,"Humility"):
            n["p"]=n["t"]=1
            return
        result = enter(g,n)
        if n["n"] == "Sylvan Primordial" and not g.has("Humility"):
            t=g.table;t.mirror(); destroyed=0
            for i in range(1,4):
                xs=[x for x in t.pieces(i) if "creature" not in x.card_types]
                if xs and t.targeted(0,max(xs,key=t.value),"destroy"):
                    destroyed+=1
            for _ in range(destroyed):
                xs=[x for x in g.lib if sim.land(x) and "Forest" in sim.typ(x).split(" — ")[-1].split()]
                if not xs:break
                x=choose(g,xs);g.lib.remove(x);g.playland(x);g.board[-1]["tap"]=True
            g.r.shuffle(g.lib)
        if n["n"] == "Thassa's Oracle" and not g.has("Humility"):
            devotion=sum(sim.mv_cost(p["n"]).count("U") for p in g.board if not p["token"] and not p["land"])
            top=g.lib[-devotion:] if devotion else []
            if top:
                del g.lib[-len(top):]
                best=choose(g,top);rest=[x for x in top if x!=best];g.r.shuffle(rest)
                g.lib=rest+g.lib+[best]
            if devotion>=len(g.lib):
                g.table.winner=0;g.table.reason="thassas_oracle"
        return result

    def res(g,n):
        handled = n in TUTORS or n in {"Jeska's Will", "Narset, Parter of Veils", "Underworld Breach"}
        if handled and hasattr(g,"table") and not g.silenced() and not g.muted and not g.safe:
            kind="unit" if sim.iscre(n) else "spell"
            if g.table.counter_development(0,kind):
                if not g.react(["Swan Song","Sink into Stupor"]):
                    g.table.note("unresolved",card=n)
                    return
        if n in TUTORS:
            k=3 if n=="Intuition" else 4
            available=list(g.lib);selected=[]
            for _ in range(k):
                x=choose(g,available)
                if x is None:break
                selected.append(x);available.remove(x)
            # Opponent gives the least useful card to the caster.
            if selected:
                worst=min(selected,key=lambda x:(g.priority(x),-sim.mv(x)))
                hand=[worst] if n=="Intuition" else [x for x in selected if x!=worst][:2]
                for x in selected:
                    g.lib.remove(x)
                    if x in hand:g.access(x,"tutor");g.hand.append(x)
                    else:g.grave.append(x)
            g.r.shuffle(g.lib);return
        if n=="Jeska's Will":
            commander=g.has(sim.cmd)
            if commander or len(g.hand)>=3:
                # Opponent hand sizes are estimated from their turns and draws.
                size=max((max(1,7+p.turns+p.extra_draws-len(p.board)*2) for p in g.table.players[1:] if p.alive),default=0)
                g.pool.extend("R"*size);g.floats.extend(Counter() for _ in range(size))
            if commander or len(g.hand)<3:
                ex=[]
                for _ in range(min(3,len(g.lib))):ex.append(g.lib.pop())
                for x in ex:g.plotted[x]=g.turn-1
            return
        if n=="Narset, Parter of Veils":
            g.addperm(n)["loyalty"]=5
            return
        if n=="Underworld Breach":
            g.addperm(n);return
        return resolve(g,n)

    def extra_action(g):
        # Escape is a cast from the graveyard, not a free return to hand.
        if g.has("Underworld Breach") and len(g.grave)>=4:
            for n in sorted(g.grave,key=lambda x:g.priority(x),reverse=True):
                if sim.landopt(n) or g.priority(n)<0 or not g.payment(n):
                    continue
                others=[x for x in g.grave if x!=n]
                if len(others)<3:continue
                g.grave.remove(n)
                g.hand.append(n)
                g._escaping=n
                return True
        diamonds=g.permanents("Lion's Eye Diamond")
        if diamonds and g.has("Underworld Breach") and len(g.grave)>=3 and g.hand:
            p=diamonds[0]
            g.board.remove(p)
            g.grave.append(p["n"])
            g.grave.extend(g.hand);g.hand=[]
            g.pool.extend("UUU");g.floats.extend(Counter() for _ in range(3))
            return True
        if g.has("Narset, Parter of Veils"):
            p=g.permanents("Narset, Parter of Veils")[0]
            if p.get("loyalty",0)>=2 and p.get("used_turn")!=g.turn and g.lib:
                p["loyalty"]-=2;p["used_turn"]=g.turn
                top=g.lib[-4:];del g.lib[-len(top):]
                x=choose(g,[a for a in top if not sim.iscre(a) and not sim.landopt(a)])
                if x:g.access(x,"tutor");g.hand.append(x)
                rest=[a for a in top if a!=x];g.r.shuffle(rest);g.lib=rest+g.lib
                return True
        return extra(g)

    def draw_trigger(g,i):
        if g.has("Smothering Tithe"):
            p=g.table.players[i+1]
            if p.mana>=2:p.mana-=2
            else:treasure(g)
    # The shared table owns Rhystic payment. Disable the legacy estimate.
    H.study=lambda g,i: None
    def enemy(g,i):
        p=g.table.players[i+1]
        if g.has("Rhystic Study"):
            if p.mana>=1:p.mana-=1
            elif len(g.lib)>g.buffer()+2:g.draw(source="Rhystic Study")
        return enemycast(g,i)

    def turn(g,t,e):
        for p in list(g.permanents("Underworld Breach")):
            g.board.remove(p);g.grave.append(p["n"])
        # Restore special mana rocks only through their paid untap ability.
        for p in g.board:
            if p["n"] in ROCKS and p.get("exhausted"):
                plan=g.generic_payment(4)
                if plan and (p["n"]=="Mana Vault" or len(g.hand)>=2):
                    g.pay(plan);p["exhausted"]=False;p["tap"]=False
        result = hero(g,t,e)
        return result

    def land_options(g,p,forcard=None):
        if p["n"]=="Glacial Chasm":return [],""
        return landopts(g,p,forcard)
    def land_play(g,n):
        result=playland(g,n)
        if n=="Glacial Chasm":
            choices=[p for p in g.board if p["land"] and p["n"]!=n]
            if choices:
                q=min(choices,key=lambda p:len(g.staticcols(p["n"])))
                g.board.remove(q);g.grave.append(q["n"])
        if n=="Field of the Dead" or any(p["n"]=="Field of the Dead" for p in g.board):
            names={p["n"] for p in g.board if p["land"]}
            if len(names)>=7:
                for _ in g.permanents("Field of the Dead"):g.token("zombie")
        return result

    def effective_power(g,p):
        return 1+p["counters"]+p["buff"] if g.has("Humility") else power(g,p)
    def effective_tough(g,p):
        return 1+p["counters"]+p["buff"] if g.has("Humility") else tough(g,p)

    def answer(g, choices):
        counter_window = any(n in choices for n in ("Swan Song", "Fierce Guardianship",
                             "Arcane Denial", "Sink into Stupor", "Flusterstorm"))
        if counter_window:
            n = "Force of Will"
            if n in g.hand:
                blue = [x for x in g.hand if x != n and "U" in sim.spellcols(x) and not sim.landopt(x)]
                if blue and g.life > 1 and not g.silenced():
                    x=min(blue,key=g.bottom_score)
                    g.hand.remove(x);g.hand.remove(n);g.life-=1
                    g.cast_log.append((g.turn,n));g.cast_triggers(n)
                    return n
            n = "Mana Drain"
            if n in g.hand and not g.silenced():
                plan=g.payment(n)
                if plan:
                    g.pay(plan);g.hand.remove(n)
                    g.cast_log.append((g.turn,n));g.cast_triggers(n)
                    g._drain_due = g.turn+1
                    g._drain_mana = 3  # abstract opponent spell mana value
                    return n
        return react(g,choices)

    old_casttriggers = H.cast_triggers
    def triggers(g,n):
        g._ability_lookup=True
        try:result = old_casttriggers(g,n)
        finally:g._ability_lookup=False
        if not sim.iscre(n) and g.has("Displacer Kitten"):
            choices=[p for p in g.board if not p["land"] and not p["token"] and
                     p["n"] not in ("Displacer Kitten", sim.cmd)]
            if choices:
                p=max(choices,key=lambda q: g.priority(q["n"]))
                if p["n"] in ("Recruiter of the Guard", "Ranger-Captain of Eos",
                              "Imperial Recruiter", "Beast Whisperer", "Esper Sentinel"):
                    g.board.remove(p)
                    returned=g.addperm(p["n"])
                    if returned["cre"]:g.enter_cre(returned)
        return result
    oldcast = H.cast
    def cast_escape(g,n,plan):
        if getattr(g,"_escaping",None)==n:
            others=sorted(g.grave,key=g.bottom_score)
            if len(others)<3:raise ValueError("Escape requires three other graveyard cards")
            for x in others[:3]:g.grave.remove(x)
            g._escaping=None
        return oldcast(g,n,plan)
    H.cast = cast_escape
    import b3,b4
    def opponent_start(start):
        def wrapped(t,i):
            result=start(t,i)
            if i and t.players[0].alive:
                draw_trigger(t.g,i-1)
            return result
        return wrapped
    b3.Table.start=opponent_start(b3.Table.start)
    b4.High.start=opponent_start(b4.High.start)
    old_mainphase=H.mainphase
    def mainphase(g):
        if g.has("The Tabernacle at Pendrell Vale") and getattr(g,"_tab_turn",None)!=g.turn:
            g._tab_turn=g.turn
            for p in list(g.creatures()):
                plan=g.generic_payment(1)
                if plan and (p["n"]==sim.cmd or g.effective_power(p)>=2):
                    g.pay(plan)
                elif p in g.board:
                    g.board.remove(p)
                    if not p["token"]:g.grave.append(p["n"])
        if getattr(g,"_drain_due",None)==g.turn:
            amount=getattr(g,"_drain_mana",0)
            g.pool.extend("C"*amount)
            g.floats.extend(Counter() for _ in range(amount))
            g._drain_due=None
        return old_mainphase(g)
    H.mainphase=mainphase
    oldcombat=H.combat
    def combat(g):
        if not g.has("Glacial Chasm"):
            return oldcombat(g)
    H.combat=combat
    oldtax=bridge.Adapter.tax
    def tax(t):
        return oldtax(t)+int(t.g.has("Grand Arbiter Augustin IV"))
    bridge.Adapter.tax=tax
    oldprevent=bridge.Adapter.damage_prevented
    def prevent(t,i):
        return oldprevent(t,i) or (i==0 and t.g.has("Glacial Chasm"))
    bridge.Adapter.damage_prevented=prevent
    H.has=has_abilities
    H.react,H.cast_triggers = answer,triggers
    H.priority, H.cost_for, H.sources, H.pay = pri,cr,src,payment
    H.enter_cre,H.resolve,H.extra_actions = en,res,extra_action
    H.enemycast,H.hero,H.land_options,H.playland = enemy,turn,land_options,land_play
    H.effective_power,H.effective_toughness = effective_power,effective_tough
