"""Convoke, hand mana, Silence and Mystic Remora for the Aragorn pilot."""
from collections import Counter
import sim
from color_mana_rules import permanent_colors


def install(choose):
    import bridge
    from dual import Four
    H=bridge.Hero
    if getattr(H,'_spell_pool_installed',False):return
    H._spell_pool_installed=True
    sources,pay,xtarget,priority=H.sources,H.pay,H.xtarget,H.priority
    resolve,main,enemy=sim.Game.resolve,H.mainphase,H.enemycast
    spend=Four.spend
    def src(g,n):
        out=sources(g,n)
        if n=='Chord of Calling':
            used={z[0]['id'] for z in out if z[0]}
            for p in g.creatures():
                if p['tap'] or p['id'] in used:continue
                opts=['C']+(['G'] if 'G' in permanent_colors(p) else [])
                out.append((p,tuple(opts),'convoke'))
        if 'Elvish Spirit Guide' in g.hand and n!='Elvish Spirit Guide':
            p=dict(id=-991,n='Elvish Spirit Guide',cre=False,land=False,token=False,tap=False)
            out.append((p,('G',),'spirit_guide'))
        return out
    def payment(g,plan):
        srcs,used=plan[:2]
        guides=sum(srcs[i][2]=='spirit_guide' for i in used)
        result=pay(g,plan)
        for _ in range(guides):
            if 'Elvish Spirit Guide' in g.hand:g.hand.remove('Elvish Spirit Guide')
        return result
    def x(g,n):
        if n=='Chord of Calling':
            for k in range(6,-1,-1):
                if g.payment(n,k):return k
            return 0
        return xtarget(g,n)
    def pri(g,n):
        if n=='Elvish Spirit Guide':return -100
        if n=='Chord of Calling':return 8
        if n=='Silence':return 8 if g.turn>=2 and len(g.hand)>=2 else -10
        if n=='Mystic Remora':return 9 if g.turn<=4 else 5
        return priority(g,n)
    def res(g,n):
        if n=='Chord of Calling':
            choices=[x for x in g.lib if sim.iscre(x) and sim.mv(x)<=g.current_x]
            target=choose(g,choices) if choices else None
            if target:
                g.lib.remove(target);g.origin(target,'direct')
                if not g.has('Containment Priest'):g.enter_cre(g.addperm(target))
            g.r.shuffle(g.lib);g.grave.append(n);return
        if n=='Silence':
            g._silence_round=g.table.round;g.grave.append(n);return
        result=resolve(g,n)
        if n=='Mystic Remora':
            for p in g.permanents(n):p['remora_cast_turn']=g.turn
        return result
    def spending(t,i,cost,why):
        line=t.plans[i]['line'] if why=='combo' and i in t.plans else None
        spell=why in ('unit','commander','ramp','engine','routine','reanimate','remove','counter','wipe','protect') or (
            why=='combo' and line in ('spell','grave','reanimate','free','artifact','commander'))
        if i and t.active==0 and getattr(t.g,'_silence_round',None)==t.round and spell:
            return False
        return spend(t,i,cost,why)
    def upkeep(g):
        for p in list(g.permanents('Mystic Remora')):
            if p.get('remora_cast_turn')==g.turn or p.get('remora_paid_turn')==g.turn:continue
            p['remora_paid_turn']=g.turn;p['age']=p.get('age',0)+1
            plan=g.paycost((p['age'],[],[])) if p['age']<=3 else None
            if plan:g.pay(plan)
            else:g.board.remove(p);g.grave.append('Mystic Remora')
        return main(g)
    def enemycast(g,i):
        if g.has('Mystic Remora'):
            p=g.table.players[i+1]
            if p.mana>=4:p.mana-=4
            elif len(g.lib)>g.buffer()+4:g.draw(source='Mystic Remora')
        return enemy(g,i)
    H.sources,H.pay,H.xtarget,H.priority,H.mainphase,H.enemycast=src,payment,x,pri,upkeep,enemycast
    sim.Game.resolve=res
    Four.spend=spending
