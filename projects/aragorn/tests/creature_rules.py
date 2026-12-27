"""Aragorn pilot choices for creature ETB and attack triggers."""
import sim

LORAN='Loran of the Third Path'
ROCCO='Rocco, Cabaretti Caterer'


def install(choose):
    import bridge
    H=bridge.Hero
    if getattr(H,'_extra_creature_rules',False):return
    H._extra_creature_rules=True
    enter,extra,xtarget=H.enter_cre,H.extra_actions,H.xtarget
    def etb(g,p):
        result=enter(g,p)
        if g.orb or g.has('Humility'):return result
        if p['n']==LORAN:
            t=g.table;t.mirror()
            legal=[x for x in t.pieces() if t.owner(x)!=0 and
                   x.card_types & {'artifact','enchantment'} and t.legal(x,'destroy',0)
                   and 'indestructible' not in x.traits]
            if legal:t.targeted(0,max(legal,key=t.value),'destroy')
        if p['n']==ROCCO and getattr(g,'lastSpell',None)==ROCCO:
            legal=[n for n in g.lib if sim.iscre(n) and sim.mv(n)<=g.current_x]
            n=choose(g,legal) if legal else None
            if n:
                g.lib.remove(n);g.origin(n,'direct')
                g.logx['tutor'][ROCCO]+=1
                if not g.has('Containment Priest'):g.enter_cre(g.addperm(n))
            g.r.shuffle(g.lib)
        return result
    def x(g,n):
        if n==ROCCO:
            for k in range(6,-1,-1):
                if g.payment(n,k):return k
            return 0
        return xtarget(g,n)
    def actions(g):
        for p in g.permanents(LORAN):
            if g.orb or p['tap'] or not g.ready(p) or len(g.lib)<=g.buffer()+3:continue
            p['tap']=True
            g.draw(source=LORAN)
            foes=[s for s in g.table.players[1:] if s.alive]
            if foes:min(foes,key=lambda s:s.extra_draws).extra_draws+=1
            return True
        return extra(g)
    H.enter_cre,H.xtarget,H.extra_actions=etb,x,actions

    triggers=H.cast_triggers
    def blink(g,n):
        result=triggers(g,n)
        if not sim.iscre(n) and g.has('Displacer Kitten') and not g.orb:
            # Blink useful ETB permanents. A token would cease to exist.
            useful={'Loran of the Third Path','Spellseeker','Eternal Witness',
                    'Imperial Recruiter','Recruiter of the Guard','Ranger-Captain of Eos',
                    'Aragorn and Arwen, Wed'}
            choices=[p for p in g.board if not p['land'] and not p['token']
                     and p['n'] in useful and p['n']!='Displacer Kitten']
            if choices:
                p=max(choices,key=lambda q:g.priority(q['n']))
                g.board.remove(p)
                q=g.addperm(p['n'])
                if q['cre']:g.enter_cre(q)
        return result
    H.cast_triggers=blink
