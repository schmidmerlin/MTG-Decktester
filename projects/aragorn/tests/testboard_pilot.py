"""Focused rules for the expanded Aragorn testboard.

Installs only in the testboard runner. The legacy adapter remains unchanged.
Opponent libraries and the stack are abstract, as in the shared Lab.
"""
import common
import testboard_cards
from collections import Counter

KING="King T'Challa"
ARW="Aragorn and Arwen, Wed"
EOW="Éowyn, Shieldmaiden"
CLAMP="Skullclamp"
GREAVES="Lightning Greaves"
MARCH="March of Otherworldly Light"
GET="Get Lost"
GIFT="Generous Gift"
BEAST="Beast Within"
CHAOS="Chaos Warp"
RES="Resculpt"
VETO="Dovin's Veto"
FLUSTER="Flusterstorm"
OFFER="An Offer You Can't Refuse"
TP="Teferi's Protection"
HI="Heroic Intervention"
VEIL="Veil of Summer"
TAM="Tamiyo's Safekeeping"
BOROS="Boros Charm"
REMOVAL=(MARCH,GET,GIFT,BEAST,CHAOS,RES)
COUNTERS=(VETO,FLUSTER,OFFER)
PROTECT=(TP,HI,VEIL,TAM,BOROS)

def can_target(n,x):
    types=x.card_types
    if n==MARCH:return bool(types & {'artifact','creature','enchantment'})
    if n==GET:return bool(types & {'creature','enchantment','planeswalker'})
    if n==RES:return bool(types & {'artifact','creature'})
    return 'land' not in types if n==GIFT else n in (BEAST,CHAOS)

def march_payment(g, target_value):
    import sim
    white=sorted((n for n in g.hand if n!=MARCH and not sim.land(n)
                  and 'W' in sim.spellcols(n)),key=g.bottom_score)
    tax=int(g.has('Thalia, Guardian of Thraben'))
    for count in range(len(white)+1):
        cost=max(0,target_value+tax-2*count)
        plan=g.paycost((cost,['W'],[]))
        if plan:return plan,white[:count]
    return None,[]


def chaos_replacement(t,owner):
    # The opponent library is abstract. Sample a permanent type from the
    # documented generic replacement distribution; spells yield no permanent.
    roll=t.r.random()
    if roll<.38:
        t.players[owner].lands+=1
        p=t.add(owner,'land');p.card_types={'land'}
        t.note('shuffle_replacement',player=owner,type='land')
    elif roll<.68:
        t.add(owner,'unit',3,3)
    elif roll<.83:
        t.add(owner,'gear')
    elif roll<.95:
        p=t.add(owner,'gear');p.card_types={'enchantment'}
    else:
        t.note('shuffle_replacement',player=owner,type='nonpermanent')


def install():
    import bridge, b3, b4
    H=bridge.Hero
    if getattr(H,'_testboard_installed',False):return
    H._testboard_installed=True
    old_priority,old_resolve,old_enter=H.priority,H.resolve,H.enter_cre
    old_combat,old_attacking,old_extra=H.combat,H.attacking,H.extra_actions
    old_draw,old_power,old_tough=H.draw,H.effective_power,H.effective_toughness
    old_hit=H.recordhit
    old_start3,old_start4=b3.Table.start,b4.High.start
    old_options,old_defend=H.options,H.defend
    old_spot=bridge.Adapter.spot
    old_stop=bridge.Adapter.stop_combo
    old_intercept=bridge.Adapter.intercept
    from profile_answers import WHITE, BLUE, GREEN, RED, BLACK, WIPES
    spell_colors={}
    for color,pool in [('W',WHITE),('U',BLUE),('G',GREEN),('R',RED),('B',BLACK)]:
        for spell in pool:spell_colors.setdefault(spell.name,set()).add(color)
    for color,pool in WIPES.items():
        for spell in pool:spell_colors.setdefault(spell.name,set()).update(color)
    def intercept(t,i,why,targets):
        prior=getattr(t,'_defending_colors',set())
        name=next((e.get('name') for e in reversed(t.log)
                   if e['event']=='opponent_spell' and e.get('player')==i),None)
        t._defending_colors=spell_colors.get(name,set())
        try:return old_intercept(t,i,why,targets)
        finally:t._defending_colors=prior

    def priority(g,n):
        if n==KING:return 9 if g.turn<=5 else 7
        if n==ARW:return 8 if len(g.creatures())>=3 else 3
        if n==EOW:return 9 if len(g.humans())>=2 else 6
        if n in (CLAMP,GREAVES):return 8 if g.creatures() else 3
        if n in REMOVAL+COUNTERS+PROTECT:return -100  # hold for a legal window
        return old_priority(g,n)

    def draw(g,k=1,source=None):
        result=old_draw(g,k,source)
        if hasattr(g,'table'):
            t=g.table; key=(t.round,t.active)
            counts=getattr(g,'_king_draws',Counter());g._king_draws=counts
            before=counts[key];counts[key]+=min(k,max(0,len(g.lib)+k))
            if before<2<=counts[key] and any(not p.get('king_transformed') for p in g.permanents(KING)):
                g.draw(source=KING)
        return result

    def opponent_start(original):
        def start(t,i):
            before=t.players[i].extra_draws
            result=original(t,i)
            g=t.g
            if any(not p.get('king_transformed') for p in g.permanents(KING)) and t.players[i].extra_draws>before:
                key=(t.round,i)
                if getattr(g,'_king_opp_key',None)!=key:
                    g._king_opp_key=key;g.draw(source=KING)
            return result
        return start

    def arwen(g,source):
        others=[p for p in g.creatures() if p is not source]
        for p in others:p['counters']+=1
        g.life+=len(others)

    def enter(g,p):
        result=old_enter(g,p)
        if p['n']==ARW and not g.orb:arwen(g,p)
        return result

    def attacking(g,attackers):
        for p in attackers[:]:
            if p['n']==ARW and not g.orb:arwen(g,p)
        return old_attacking(g,attackers)

    def combat(g):
        if len(g.board)>200:raise RuntimeError("BoardBudgetExceeded: pilot board exceeds 200")
        return old_combat(g)

    def extra(g):
        for p in g.permanents(KING):
            if not g.orb and not p.get('king_transformed') and not g.combat_done:
                plan=g.payment(KING,0)
                # The front costs 1WU; transforming costs 4WU.
                src,used,rem,spent=plan if plan else (None,None,None,None)
                old=g.extraCost
                try:
                    g.extraCost=(4,['W','U'],[])
                    plan=g.paycost(g.extraCost)
                finally:g.extraCost=old
                if plan and len(g.hand)<=3:
                    g.pay(plan);p['king_transformed']=True;p['p']=3;p['t']=3;p['double']=True
                    g.table.note('transform',card=KING)
                    return True
        if g.has(GREAVES):
            opts=[p for p in g.creatures() if p['id']!=g.greaves_id]
            if opts and not g.combat_done:
                p=max(opts,key=lambda p:(p['n']==simcmd(),not g.ready(p),g.effective_power(p)))
                g.greaves_id=p['id']
        return old_extra(g)

    def simcmd():
        import sim
        return sim.cmd

    def recordhit(g,i,p,d):
        result=old_hit(g,i,p,d)
        if p.get('king_transformed') and d>0:
            hits=min(2,max(1,d//max(1,g.effective_power(p))))
            g.draw(hits,source=KING)
        return result

    def power(g,p):
        return old_power(g,p)+int(p['id']==getattr(g,'clamp_id',None))
    def tough(g,p):
        base=old_tough(g,p)-int(p['id']==getattr(g,'clamp_id',None))
        return base

    def options(g,kind,ps,des=False):
        opts=old_options(g,kind,ps,des)
        t=g.table
        held,lock,reacting=g.held,g.lock,g.reacting
        try:
            g.held=set();g.lock=set();g.reacting=True
            ids={p['id'] for p in ps}
            for n in (TP,):
                if n in g.hand and g.payment(n):opts[n]=ids
            for n in (HI,BOROS):
                if des and n in g.hand and g.payment(n):opts[n]=ids
            if kind=='spot' and TAM in g.hand and g.payment(TAM) and ps:
                q=max(ps,key=lambda p:(g.iskey(p),g.effective_power(p)))
                opts[TAM]={q['id']}
            colors=getattr(t,'_defending_colors',set())
            if kind=='spot' and VEIL in g.hand and g.payment(VEIL) and colors & set('UB'):opts[VEIL]=ids
            return opts
        finally:g.held,g.lock,g.reacting=held,lock,reacting

    def defend(g,ps,opts,i):
        new=[n for n in (HI,BOROS,TAM,VEIL,VETO,FLUSTER,OFFER) if n in opts]
        # Counter the spell if legal; otherwise use the matching protection.
        if not new:return old_defend(g,ps,opts,i)
        choice=next((n for n in (VETO,FLUSTER,OFFER,HI,BOROS,TAM,VEIL) if n in new),None)
        if not g.react([choice]):return old_defend(g,ps,{k:v for k,v in opts.items() if k not in new},i)
        saved=[p for p in ps if p['id'] in opts[choice]]
        if choice==TAM:g.life+=2
        if choice==VEIL:g.draw(source=VEIL)
        g.rescue(choice,saved)
        return choice,opts[choice]

    def spot(t,x):
        if not t.players[0].alive:return
        g=t.g; opts=[]; exiles={}
        for n in REMOVAL:
            if n not in g.hand or not can_target(n,x):continue
            mode='destroy' if n in (GET,GIFT,BEAST) else 'shuffle' if n==CHAOS else 'exile'
            if not t.legal(x,mode,0):continue
            if n==MARCH:
                # X is the target's mana value, or zero for tokens.
                import sim
                mv=0 if x.token else 2 if x.kind=='mana_rock' else 4
                plan,exiles[n]=march_payment(g,mv)
            else:plan=g.payment(n)
            if plan:opts.append((n,plan,mode))
        if not opts:return old_spot(t,x)
        n,plan,mode=min(opts,key=lambda a:len(a[1][1]))
        owner=t.owner(x)
        g.pay(plan)
        for card in exiles.get(n,[]):g.hand.remove(card)
        g.hand.remove(n);g.cast_log.append((g.turn,n));g.cast_triggers(n)
        if t.targeted(0,x,mode):
            if n in (GIFT,BEAST,RES):
                t.add(owner,'unit',4 if n==RES else 3,4 if n==RES else 3,token=True)
            if n==GET:
                for _ in range(2):t.add(owner,'gear',token=True).name='Map'
            if n==CHAOS:
                chaos_replacement(t,owner)
        t.note('pilot_interaction',name=n)

    def stop(t,i):
        if t.players[0].alive:
            line=t.plans[i]['line'] if hasattr(t,'plans') else 'spell'
            choices=([VETO,OFFER] if line not in ('commander','tap','ability') else [])
            if line in ('spell','grave','reanimate','free'):choices.append(FLUSTER)
            n=t.g.react(choices)
            if n:
                t.note('combo_stopped',player=i,by=0,card=n);return True
        return old_stop(t,i)

    H.priority,H.draw,H.enter_cre,H.attacking,H.combat,H.extra_actions=priority,draw,enter,attacking,combat,extra
    H.recordhit=recordhit
    H.effective_power,H.effective_toughness=power,tough
    H.options,H.defend=options,defend
    bridge.Adapter.spot,bridge.Adapter.stop_combo,bridge.Adapter.intercept=spot,stop,intercept
    b3.Table.start,b4.High.start=opponent_start(old_start3),opponent_start(old_start4)
