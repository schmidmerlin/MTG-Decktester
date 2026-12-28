"""Reusable utility creature mechanics with injected pilot decisions."""
import sim


def install(choose, meddling_name, bodyguard_target, protect_permanent, activate_faerie):
    import bridge
    from dual import Four
    H=bridge.Hero
    if getattr(H,'_utility_pool_installed',False):return
    H._utility_pool_installed=True
    enter,attack,combat,hit,cast,extra=H.enter_cre,H.attacking,H.combat,H.recordhit,H.cast_triggers,H.extra_actions
    from creature_tutor_rules import search_to_hand,spellseeker_eligible,return_from_grave
    add,intercept,legal=bridge.Adapter.add,bridge.Adapter.intercept,Four.legal
    def entering(g,p):
        result=enter(g,p)
        if g.orb or g.has('Humility'):return result
        n=p['n']
        if n!='Delney, Streetwise Lookout' and g.has('Delney, Streetwise Lookout') and g.effective_power(p)<=2:
            if n=='Spellseeker':search_to_hand(g,spellseeker_eligible,choose,n)
            elif n=='Eternal Witness':return_from_grave(g,lambda game, choices:choose(game,choices))
            elif n=='Loran of the Third Path':
                t=g.table;t.mirror()
                legal=[x for x in t.pieces() if t.owner(x)!=0 and x.card_types & {'artifact','enchantment'} and t.legal(x,'destroy',0)]
                if legal:t.targeted(0,max(legal,key=t.value),'destroy')
        if n=='Dauntless Bodyguard':
            options=[q for q in g.creatures() if q is not p]
            target=bodyguard_target(g,options)
            p['bodyguard_target']=target['id'] if target else None
        elif n=='Guardian of Faith':
            targets=getattr(g,'_guardian_targets',set())
            if targets:
                saved=[q for q in g.creatures() if q is not p and q['id'] in targets and not g.shroud(q)]
                g.phase(saved)
        elif n=='Éowyn, Fearless Knight':
            t=g.table;t.mirror()
            options=[x for x in t.units() if t.owner(x) and x.power>g.effective_power(p) and t.legal(x,'exile',0)]
            if options:
                x=max(options,key=t.value);colors=set(x.traits)&{'white','blue','black','red','green'}
                owner=t.owner(x)
                if t.targeted(0,x,'exile'):
                    p['eowyn_exiled']=(x, owner)
                    g._legend_protection=(g.turn,colors)
        elif n=='Meddling Mage':
            p['named_card']=meddling_name(g)
        return result
    def attackers(g,a):
        if not hasattr(g,'_recon_attackers'):g._recon_attackers=set()
        g._recon_attackers.update(p['id'] for p in a)
        return attack(g,a)
    def combats(g):
        g._recon_attackers=set()
        g._recon_returned=set()
        g._recon_turn=g.turn
        from collections import Counter
        if not hasattr(g,'recon_metrics'):g.recon_metrics=Counter()
        result=combat(g)
        if g.has('Reconnaissance'):
            for p in g.creatures():
                if p['id'] in g._recon_attackers and p['tap']:
                    p['tap']=False
                    g._recon_returned.add(p['id'])
                    g.recon_metrics['postcombat_untaps']+=1
        return result
    def hits(g,i,p,d):
        result=hit(g,i,p,d)
        if p['n']=='Ragavan, Nimble Pilferer' and d>0 and not g.orb and not g.has('Humility'):
            g._treasures=getattr(g,'_treasures',0)+1
        return result
    def triggers(g,n):
        result=cast(g,n)
        if g.has('Ledger Shredder') and not g.orb and not g.has('Humility'):
            count=sum(t==g.turn for t,_ in g.cast_log)
            if count==2:
                for p in list(g.permanents('Ledger Shredder')):
                    g.draw(source='Ledger Shredder')
                    if g.hand:
                        discard=min(g.hand,key=g.bottom_score);g.hand.remove(discard);g.grave.append(discard)
                        if not sim.landopt(discard):p['counters']+=1
        return result
    def actions(g):
        if g.has('Faerie Mastermind') and not g.orb and not g.has('Humility') and activate_faerie(g):
            plan=g.paycost((3,['U'],[]))
            if plan:
                g.pay(plan);g._faerie_activation=g.turn;g.draw(source='Faerie Mastermind')
                for s in g.table.players[1:]:
                    if s.alive:s.extra_draws+=1
                return True
        return extra(g)
    def adding(t,i,*a,**kw):
        x=add(t,i,*a,**kw)
        if i and x.kind=='unit' and t.g.has('Thalia, Heretic Cathar') and not t.g.orb and not t.g.has('Humility'):
            x.tapped=True
            units=t.units(i)
            if x in units:
                idx=units.index(x)
                if idx<len(t.g.units[i-1]):t.g.units[i-1][idx][2]=True
        return x
    def legality(t,x,mode,actor):
        if actor and t.owner(x)==0 and t.g.has('Sigarda, Font of Blessings') and not t.g.orb and not t.g.has('Humility'):
            if x.ref and x.ref['n']!='Sigarda, Font of Blessings':return False
        return legal(t,x,mode,actor)
    def defending(t,i,why,targets):
        if intercept(t,i,why,targets):return True
        if not i or t.g.orb or t.g.has('Humility'):return False
        ps=[x.ref for x in targets if t.owner(x)==0 and x.ref in t.g.board and x.ref['cre']]
        if ps and 'Guardian of Faith' in t.g.hand and any(protect_permanent(t.g,q) for q in ps):
            g=t.g;plan=g.payment('Guardian of Faith')
            if plan:
                g._guardian_targets={q['id'] for q in ps}
                try:g.cast('Guardian of Faith',plan)
                finally:g._guardian_targets=set()
                return why=='removal'
        if t.mode!='destroy':return False
        g=t.g
        qs=[x.ref for x in targets if t.owner(x)==0 and x.ref in g.board and x.ref['cre']]
        if not qs:return False
        if not g.has('Dauntless Bodyguard') and not g.has('Saffi Eriksdotter'):return False
        score=lambda q: 0 if q['token'] else g.priority(q['n'])
        for q in sorted(qs,key=score,reverse=True):
            if not protect_permanent(g,q):continue
            for p in list(g.permanents('Dauntless Bodyguard')):
                if p.get('bodyguard_target')==q['id'] and p is not q:
                    g.board.remove(p);g.grave.append(p['n'])
                    if hasattr(g,'creature_died'):g.creature_died(p)
                    if q['id'] in t.links:t.shields.add(t.links[q['id']].uid)
                    return False
            for p in list(g.permanents('Saffi Eriksdotter')):
                if p is q:continue
                q['_saffi_return_turn']=g.turn
                g.board.remove(p);g.grave.append(p['n'])
                if hasattr(g,'creature_died'):g.creature_died(p)
                return False
        return False
    pay=H.pay
    def payment(g,plan):
        src,used,_,_=plan
        returned=getattr(g,'_recon_returned',set()) if getattr(g,'_recon_turn',None)==g.turn and g.combat_done else set()
        for i,out in used.items():
            p=src[i][0]
            if p is not None and p['id'] in returned:
                g.recon_metrics['mana_activations_after_untap']+=1
                g.recon_metrics['mana_generated_after_untap']+=len(out)
                returned.discard(p['id'])
        return pay(g,plan)
    H.pay=payment
    H.enter_cre,H.attacking,H.combat,H.recordhit,H.cast_triggers,H.extra_actions=entering,attackers,combats,hits,triggers,actions
    bridge.Adapter.add,Four.legal,bridge.Adapter.intercept=adding,legality,defending
    # Return only creatures that actually died during the marked turn.
    remove=bridge.Adapter.remove
    def removing(t,x,mode,cause,actor):
        q=x.ref if t.owner(x)==0 else None
        marked=q and q.get('_saffi_return_turn')==t.g.turn
        result=remove(t,x,mode,cause,actor)
        if result and marked and mode in ('destroy','sacrifice') and not q['token']:
            g=t.g
            if q['n'] in g.grave:g.grave.remove(q['n'])
            p=g.addperm(q['n']);g.enter_cre(p)
        if result and q and q['n']=='Éowyn, Fearless Knight' and 'eowyn_exiled' in q and mode!='phase':
            old,owner=q['eowyn_exiled']
            if owner and t.players[owner].alive and not old.commander and not old.token:
                t.add(owner,old.kind,old.power,old.tough,old.traits)
        return result
    bridge.Adapter.remove=removing

    # A named spell cannot be selected as an answer or cast as a commander.
    options,commander,start=Four.options,Four.commander_wanted,Four.start
    def named(t):
        return {p.get('named_card') for p in t.g.permanents('Meddling Mage')} if not t.g.orb and not t.g.has('Humility') else set()
    def answers(t,i,kind):
        banned=named(t)
        return [c for c in options(t,i,kind) if c['spell'].name not in banned]
    def wanted(t,i,cost):
        profile=t.players[i].archetype
        name={'board':'Aurelia, the Warleader','control':"Y'shtola, Night's Blessed"}.get(profile)
        return name not in named(t) and commander(t,i,cost)
    def starting(t,i):
        p=t.players[i];before=p.extra_draws
        result=start(t,i)
        if i and t.g.has('Faerie Mastermind') and not t.g.orb and not t.g.has('Humility') and p.extra_draws>before:
            t.g.draw(source='Faerie Mastermind')
        return result
    Four.options,Four.commander_wanted,Four.start=answers,wanted,starting

    # Opponent library searches are abstracted by the profiles. This helper
    # supplies the legal search window to any explicit search action.
    def search_window(t,player,library):
        restricted=player!=0 and t.g.has('Aven Mindcensor') and not t.g.orb and not t.g.has('Humility')
        return list(library[:4] if restricted else library)
    Four.search_window=search_window
    spending=Four.spend
    def spending_spells(t,i,cost,why):
        ok=spending(t,i,cost,why)
        if ok and i and why in ('unit','commander','ramp','engine','routine','reanimate','remove','counter','wipe','protect'):
            counts=getattr(t,'_spell_counts',{})
            key=(t.round,i);counts[key]=counts.get(key,0)+1;t._spell_counts=counts
            if counts[key]==2 and t.g.has('Ledger Shredder') and not t.g.orb and not t.g.has('Humility'):
                for p in list(t.g.permanents('Ledger Shredder')):
                    g=t.g;g.draw(source='Ledger Shredder')
                    if g.hand:
                        n=min(g.hand,key=g.bottom_score);g.hand.remove(n);g.grave.append(n)
                        if not sim.landopt(n):p['counters']+=1
        return ok
    Four.spend=spending_spells
