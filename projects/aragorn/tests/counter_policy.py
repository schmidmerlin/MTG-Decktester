"""Counterspell choices against the abstract opponent combo windows."""
import testboard_pilot as cards


def legal_counters(line, mana_left, spells_before):
    # The opponent model uses these lines for noncreature instant/sorcery spells.
    if line in ('spell','grave','reanimate'):
        choices=[cards.VETO,cards.OFFER]
        if mana_left < 1+spells_before:choices.append(cards.FLUSTER)
        return choices
    if line == 'artifact':
        return [cards.VETO,cards.OFFER]
    return []


def extra_counter(g,line):
    import sim
    if line in ('tap','ability','free'):return None
    if 'Mana Drain' in g.hand:
        plan=g.payment('Mana Drain')
        if plan:
            g.pay(plan);g.hand.remove('Mana Drain')
            g.cast_log.append((g.turn,'Mana Drain'));g.cast_triggers('Mana Drain')
            g._drain_due=g.turn+1
            g._drain_mana={'spell':6,'grave':3,'reanimate':2,'artifact':3,'commander':4}.get(line,3)
            return 'Mana Drain'
    if 'Force of Will' in g.hand and g.life>1:
        blue=[n for n in g.hand if n!='Force of Will' and 'U' in sim.spellcols(n) and not sim.landopt(n)]
        if blue:
            pitched=min(blue,key=g.bottom_score)
            g.hand.remove(pitched);g.hand.remove('Force of Will');g.life-=1
            g.cast_log.append((g.turn,'Force of Will'));g.cast_triggers('Force of Will')
            return 'Force of Will'
    return None


def install():
    import bridge
    H=bridge.Hero
    if getattr(H,'_counter_policy_installed',False):return
    H._counter_policy_installed=True
    previous=bridge.Adapter.stop_combo
    def stop(t,i):
        if not t.players[0].alive:return previous(t,i)
        line=t.plans[i]['line'] if hasattr(t,'plans') and i in t.plans else None
        if line is None:return previous(t,i)
        before=sum(1 for e in t.log if e.get('event')=='opponent_spell'
                   and e.get('round')==t.round and e.get('active')==t.active)
        if t.active==0:before+=sum(turn==t.round for turn,_ in t.g.cast_log)
        choices=legal_counters(line,t.players[i].mana,before)
        n=t.g.react(choices)
        if n:
            if n==cards.OFFER:t.players[i].mana+=2
            t.note('combo_stopped',player=i,by=0,card=n)
            return True
        # Delegate other legal responses, without the unfiltered testboard
        # counter policy selecting an illegal spell.
        if line in ('tap','ability'):return False
        n=extra_counter(t.g,line)
        if n:
            t.note('combo_stopped',player=i,by=0,card=n);return True
        fallback=['Sink into Stupor']
        if line in ('spell','grave','reanimate'):fallback.insert(0,'Swan Song')
        n=t.g.react(fallback)
        if n:
            if n=='Swan Song':t.add(i,'unit',2,2,('flying',),token=True)
            t.note('combo_stopped',player=i,by=0,card=n);return True
        return False
    bridge.Adapter.stop_combo=stop
    from dual import Four
    old_answer=Four.answer
    def answer(t,i,kind,why):
        if i or why!='combo' or kind=='remove' or not t.players[0].alive:
            return old_answer(t,i,kind,why)
        line=t.line
        before=sum(e.get('event')=='opponent_spell' and e.get('round')==t.round
                   and e.get('active')==t.active for e in t.log)
        n=t.g.react(legal_counters(line,t.players[t.caster].mana,before))
        if n==cards.OFFER:t.players[t.caster].mana+=2
        if not n:n=extra_counter(t.g,line)
        if not n and line not in ('tap','ability','free'):
            choices=['Arcane Denial','Sink into Stupor']
            if line in ('spell','grave','reanimate'):choices.insert(0,'Swan Song')
            if line in ('spell','grave','reanimate','artifact','commander'):
                choices.insert(0,'Fierce Guardianship')
            n=t.g.react(choices)
        if n:
            if n=='Swan Song':t.add(t.caster,'unit',2,2,('flying',),token=True)
            t.note('combo_stopped',player=t.caster,by=0,card=n)
            return True
        return False
    Four.answer=answer
    old_intercept=bridge.Adapter.intercept
    def intercept(t,i,why,targets):
        if i and t.players[0].alive:
            event=next((e for e in reversed(t.log)
                        if e.get('event')=='opponent_spell' and e.get('player')==i
                        and e.get('round')==t.round and e.get('active')==t.active),None)
            if event and event.get('kind') in ('remove','wipe'):
                before=max(0,sum(e.get('event')=='opponent_spell' and
                    e.get('round')==t.round and e.get('active')==t.active for e in t.log)-1)
                n=t.g.react(legal_counters('spell',t.players[i].mana,before))
                if not n:n=extra_counter(t.g,'spell')
                if n:
                    if n==cards.OFFER:t.players[i].mana+=2
                    t.note('countered',player=i,by=0,card=n,kind=why)
                    return True
        return old_intercept(t,i,why,targets)
    bridge.Adapter.intercept=intercept
