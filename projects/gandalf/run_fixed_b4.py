"""Fixed Gandalf reference against the Lab B4 opponent model."""
import argparse
import gzip
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .audit import HERE, ROOT
from .run_fixed_baseline import reference, report
from .run_pool import observations
from .throughput_loop_policy import LoopSafePilot
import b4
import core
from combat_blueprint import CombatBlueprint


class GandalfB4(LoopSafePilot, b4.High):
    # The Gandalf base inherits b3.Table. Route opponent operations to the
    # B4 model explicitly where the two tables define the same method.
    allowed = b4.High.allowed
    control_profiles = b4.High.control_profiles

    def setup_seats(self):
        return core.Table.setup_seats(self)

    def start(self, i):
        if not i:
            return super().start(i)
        CombatBlueprint.start(self, i)
        self.refresh_answers(i)

    def develop(self, i):
        return b4.High.develop(self, i) if i else super().develop(i)

    def combat(self, i):
        return b4.High.combat(self, i) if i else super().combat(i)

    def finisher(self, i):
        own = self.boosts
        self.boosts = getattr(self, 'opponent_boosts', [])
        try:
            return b4.High.finisher(self, i)
        finally:
            self.opponent_boosts = self.boosts
            self.boosts = own

    def finish(self):
        own = self.boosts
        self.boosts = getattr(self, 'opponent_boosts', [])
        try:
            return b4.High.finish(self)
        finally:
            self.opponent_boosts = []
            self.boosts = own

    def attack_willingness(self, i, x):
        own = self.boosts
        self.boosts = getattr(self, 'opponent_boosts', [])
        try:
            return b4.High.attack_willingness(self, i, x)
        finally:
            self.boosts = own

    def policy_bonus(self, *args):
        return core.Table.policy_bonus(self, *args)

    def equipment_income(self, *args):
        return core.Table.equipment_income(self, *args)

    def refresh_modifiers(self):
        return core.Table.refresh_modifiers(self)


def game(seed, seat, main):
    cfg=b4.High.default_config()
    pod=[b4.plan(seed,i)['kind'] for i in range(3)]
    t=GandalfB4(['pilot',*pod],seed=seed,config=cfg)
    t.setup()
    t.load_deck(main)
    order=[(j-seat)%4 for j in range(4)]
    for rnd in range(1,cfg.limit+1):
        t.round=rnd
        t.begin_round()
        for i in order:
            if i not in t.live(): continue
            t.phase='main'
            if i==0:
                t.own_turn()
                while 0 in t.extra_turns and t.winner is None:
                    t.extra_turns.remove(0)
                    t.own_turn()
            else:
                t.start(i)
                t.develop(i)
                t.check()
                if t.winner is None: t.combat(i)
                if t.postcombat and t.winner is None and i in t.live():
                    t.phase='post'
                    t.develop(i)
            t.check()
            t.finish()
            if t.winner is not None: break
        if t.winner is not None: break
    outcome={None:'limit',-1:'draw',0:'win'}.get(t.winner,'loss')
    return dict(outcome=outcome,round=t.round,events=t.log)


def batch(args):
    start,end,seed,main=args
    rows=[]
    for i in range(start,end):
        g=game(seed+i,i%4,main)
        seen=observations(g,set(main)|{'Gandalf, Party Guest'})
        rows.append(dict(seed=seed+i,seat=i%4,outcome=g['outcome'],round=g['round'],
                         **{k:sorted(v) for k,v in seen.items()}))
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--workers',type=int,default=6)
    p.add_argument('--seed',type=int,default=25200000)
    a=p.parse_args()
    deck=reference()
    if not a.execute:
        print(json.dumps(dict(bracket='B4',games=600,seed=a.seed,main=deck),indent=2));return
    from tools.pool_readiness import check_pool
    gate=check_pool(ROOT,deck+['Gandalf, Party Guest'],[
        'projects/gandalf/pilot_validation.json','projects/gandalf/pool_validation.json',
        'projects/gandalf/fixed_baseline_validation.json'])
    if not gate['ready']:raise RuntimeError(str(gate))
    a.out.mkdir(parents=True,exist_ok=False)
    files=sorted(HERE.glob('*.py'))+[HERE/'fixed_swap_reference.json',HERE/'throughput_oracle.json',HERE/'oracle.json']
    manifest=dict(bracket='B4',games=600,seed_start=a.seed,seat='i % 4',
        pilot='GandalfB4',opponents='Lab b4.High',main=deck,
        source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        lab_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in (ROOT/'baseline_v06/Lab').glob('*.py')})
    (a.out/'run.json').write_text(json.dumps(manifest,indent=2)+'\n')
    rows=[]
    jobs=[(i,min(i+20,600),a.seed,deck) for i in range(0,600,20)]
    with ProcessPoolExecutor(max_workers=min(8,max(1,a.workers))) as pool:
        for result in pool.map(batch,jobs):
            rows.extend(result)
            print(f'{len(rows)}/600',flush=True)
    with gzip.open(a.out/'games.jsonl.gz','wt') as f:
        for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
    report(a.out,rows,deck)
    s=json.loads((a.out/'summary.json').read_text());s['bracket']='B4'
    (a.out/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    from .render_fixed_baseline import render
    render(a.out)
    for name in ('cards.csv','selection.json','report.html'):
        p=a.out/name
        p.write_text(p.read_text().replace('B3','B4').replace('N1000','N600').replace('1,000 games','600 games'))


if __name__=='__main__':main()
