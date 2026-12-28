"""Accepted expanded pool. Planning is separate from validated simulation."""
import argparse
import json
import re
from pathlib import Path
from collections import Counter

import run_combined_exploratory as base
import testboard_cards

ROOT=Path(__file__).resolve().parents[3]
manifest=json.loads((ROOT/'projects/aragorn/accepted_exploratory_pool.json').read_text())
entries=manifest['cards']
names=[c['name'] for c in entries]
assert len(names)==len(set(names))
assert not set(names)&set(base.engine.original_main)

# Register Oracle metadata for type checking and reporting. Metadata does not
# implement rules or establish pilot readiness.
for c in entries:
    if c['source']!='research':continue
    m=dict(c['metadata'])
    m['colors']=m.get('colors') or []
    base.gc.metadata.cards[c['name']]=m
    base.engine.bridge.PIPS[c['name']]=re.findall(r'\{([^}]+)\}',m.get('mana_cost') or '')

import creature_tutor_rules
from aragorn_policy import choose, choose_x, blink_target, spell_priority
creature_tutor_rules.install(choose)
import sac_tutor_rules
sac_tutor_rules.install(choose)
import multicolor_triggers
multicolor_triggers.install()
import finale_rules
finale_rules.install(choose)
import combat_triggers
combat_triggers.install()
import counter_policy
counter_policy.install()
import equipment_rules
equipment_rules.install()
import color_mana_rules
color_mana_rules.install()
import creature_rules
creature_rules.install(choose, choose_x, blink_target)
import attack_rules
attack_rules.install()
import humility_rules
humility_rules.install()
import spell_rules
spell_rules.install(choose, choose_x, spell_priority)
import utility_creature_rules
from aragorn_policy import (meddling_name, bodyguard_target, protect_permanent, activate_faerie)
utility_creature_rules.install(choose, meddling_name, bodyguard_target, protect_permanent, activate_faerie)
import recon_policy
import bridge
recon_policy.install(bridge.Hero)
import branch_card_rules
branch_card_rules.install()

def validate():
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from pool_readiness import check_pool
    return check_pool(ROOT,names,["tools/card_rules_registry.json",
                                   "projects/aragorn/pilot_validation.json"])


def main():
    import subprocess, sys
    from multiprocessing import Pool
    from collections import Counter
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan-only',action='store_true')
    p.add_argument('--workers',type=int,default=4)
    a=p.parse_args()
    a.out=a.out.resolve()
    if not 1<=a.workers<=32:p.error('workers must be 1–32')
    variants=list(base.sample_variants(base.engine.original_main,names,8,120,20261227))
    validation=validate() if not a.plan_only else None
    if validation is not None and not validation['ready']:
        p.exit(2, 'Pool validation failed. Implement and test the missing rules before running.\n'
               + json.dumps(validation,ensure_ascii=False,indent=2)+'\n')
    a.out.mkdir(parents=True,exist_ok=False)
    counts=Counter(n for v in variants for n in v['added'])
    base.write_json(a.out/'selection.json',variants)
    config=dict(status='plan_only' if a.plan_only else 'running',bracket='B4',
        swaps=8,variants=120,games_per_variant=40,games_completed=0,
        selection_seed=20261227,gc_limits=False,
        land_count=sum(map(base.is_land,base.engine.original_main)),pool=names,
        pool_sha256=base.digest(names),validation=validation,
        pool_manifest='projects/aragorn/accepted_exploratory_pool.json',
        planned_inclusions=dict(counts))
    base.write_json(a.out/'run.json',config)
    if a.plan_only:
        print('Plan only:',len(names),'candidates')
        return
    jobs=(("B4",v,12000+v['id']*40+j) for v in variants for j in range(40))
    outcomes=Counter()
    with (a.out/'games.jsonl').open('x',encoding='utf8') as f, Pool(a.workers) as workers:
        for result in workers.imap(base.engine.task,jobs,chunksize=1):
            outcomes[result['outcome']]+=1
            f.write(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
    config.update(status='failed' if outcomes['error'] else 'finished',
                  games_completed=sum(outcomes.values()),outcomes=dict(outcomes))
    base.write_json(a.out/'run.json',config)
    if outcomes['error']:raise SystemExit('Technical errors recorded; review before reporting.')
    subprocess.run([sys.executable,str(Path(__file__).with_name('report_randomswap.py')),
                    str(a.out),str(a.out/'report'),'--pool',
                    str(ROOT/'projects/aragorn/accepted_exploratory_pool.json')],check=True,cwd=ROOT)


# Shared multiplayer land entry conditions.
import multiplayer_land_rules
multiplayer_land_rules.install(base.engine.bridge.Hero)

if __name__=='__main__':main()
