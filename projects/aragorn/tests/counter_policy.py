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
        fallback=['Sink into Stupor']
        if line in ('spell','grave','reanimate'):fallback.insert(0,'Swan Song')
        n=t.g.react(fallback)
        if n:
            if n=='Swan Song':t.add(i,'unit',2,2,('flying',),token=True)
            t.note('combo_stopped',player=i,by=0,card=n);return True
        return False
    bridge.Adapter.stop_combo=stop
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
                if n:
                    if n==cards.OFFER:t.players[i].mana+=2
                    t.note('countered',player=i,by=0,card=n,kind=why)
                    return True
        return old_intercept(t,i,why,targets)
    bridge.Adapter.intercept=intercept
