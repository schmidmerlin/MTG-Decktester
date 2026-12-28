"""Aragorn's decisions for Reconnaissance, using visible combat information."""
import sim


def install(hero):
    def withdraw(g,p,blocker,damage,opponent):
        # The abstract blocker tuple uses power as its toughness estimate too.
        # First strike can remove the threat before it deals damage.
        toughness=g.effective_toughness(p)
        if blocker[0]<toughness:
            return False
        if g.first(p) and damage>=blocker[0]:
            return False
        if p.get('king_transformed') or p['n']=='Toski, Bearer of Secrets':
            return False
        if p['n']==sim.cmd:
            return True
        # Preserve valuable attackers when the trade is unfavourable.
        # A token that cannot trade is still useful as a future blocker.
        return damage < blocker[0] or g.effective_power(p)>=blocker[0]+2

    def extra(g,available,chosen):
        # The attack can be followed by an end-of-combat untap. Only add
        # creatures with a plausible safe lane and a usable mana ability.
        # Do not spend held resources or assume unknown opponent cards.
        if not g.live() or g.protected:
            return chosen
        held=getattr(g,'held',set()) | getattr(g,'lock',set())
        mana={p['id'] for p,opts,_ in g.sources(sim.cmd) if p and p['cre'] and opts}
        result=list(chosen)
        for p in available:
            if p in result or p['id'] not in mana or p['id'] in held:
                continue
            if any(not g.blockers(i,p) for i in g.live()):
                result.append(p)
        return result

    hero.recon_choose_withdrawal=withdraw
    hero.recon_extra_attackers=extra
