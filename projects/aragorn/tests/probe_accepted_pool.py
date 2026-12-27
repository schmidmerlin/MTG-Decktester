"""Diagnostic only. Force each candidate into a short B4 game.

Checks metadata, casting/payment and resolution for crashes. It does not
certify card rules or produce win-rate estimates.
"""
import argparse
import json
from pathlib import Path
import run_accepted_exploratory as runner
import testboard_cards
import sim


def probe(name, seed):
    four=runner.base.engine.common.Four
    original=four.__init__
    observed={}
    def setup(table,*args,**kwargs):
        original(table,*args,**kwargs)
        g=table.g
        zone=g.lib if name in g.lib else g.hand if name in g.hand else None
        if zone is None:
            observed['status']='not_in_deck'
            return
        if sim.land(name):
            zone.remove(name)
            g.playland(name)
            observed['status']='land_played'
            return
        if zone is g.lib:
            g.lib.remove(name);g.hand.append(name)
        # Provide legal additional costs in this diagnostic scenario.
        if name == 'Crop Rotation':
            land=next(n for n in g.lib if sim.land(n) and n not in sim.FETCH)
            g.lib.remove(land);g.playland(land)
        if name in ('Natural Order','Neoform','Eldritch Evolution'):
            n=next(n for n in g.lib if sim.iscre(n) and 'G' in sim.spellcols(n))
            g.lib.remove(n);g.enter_cre(g.addperm(n))
        g.pool.extend('WURGCC'*5)
        from collections import Counter
        g.floats.extend(Counter() for _ in range(30))
        plan=g.payment(name)
        if plan is None:
            observed['status']='no_payment'
            return
        g.cast(name,plan)
        observed['status']='cast'
    four.__init__=setup
    try:
        old=next(n for n in runner.base.engine.original_main if not sim.landopt(n))
        result=runner.base.engine.task(('B4',dict(id=0,removed=[old],added=[name]),seed))
        if result['outcome']=='error':
            return dict(card=name,status='error',error=result.get('error'))
        return dict(card=name,**observed)
    except Exception as exc:
        return dict(card=name,status='error',error=repr(exc))
    finally:four.__init__=original


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    results=[probe(name,13000+i) for i,name in enumerate(runner.names)]
    a.out.write_text(json.dumps(dict(status='diagnostic_only',results=results),
                                indent=2,ensure_ascii=False)+'\n')
    from collections import Counter
    print(dict(Counter(x['status'] for x in results)))
if __name__=='__main__':main()
