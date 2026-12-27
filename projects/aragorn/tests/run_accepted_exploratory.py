"""Accepted expanded pool. Planning is separate from validated simulation."""
import argparse
import json
import re
from pathlib import Path
from collections import Counter

import run_combined_exploratory as base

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

def pending():
    # The prior combined pilot was explicitly left unvalidated. New research
    # cards have metadata only. Never infer readiness from successful casts.
    old_pending=set(base.pending_cards())
    return [c['name'] for c in entries if c['source']=='research' or c['name'] in old_pending]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--plan-only',action='store_true')
    a=p.parse_args()
    variants=list(base.sample_variants(base.engine.original_main,names,8,120,20261227))
    if not a.plan_only:
        p.exit(2, 'Rules require implementation and targeted validation before simulation.\\n'
               + '\\n'.join(pending())+'\\n')
    a.out.mkdir(parents=True,exist_ok=False)
    counts=Counter(n for v in variants for n in v['added'])
    base.write_json(a.out/'selection.json',variants)
    base.write_json(a.out/'run.json',dict(status='plan_only',bracket='B4',swaps=8,
        variants=120,games_per_variant=40,games_completed=0,selection_seed=20261227,
        gc_limits=False,land_count=sum(map(base.is_land,base.engine.original_main)),
        pool=names,pool_sha256=base.digest(names),pending=pending(),
        planned_inclusions=dict(counts)))
    print('Plan only:',len(names),'candidates;',len(pending()),'require rules or validation')

if __name__=='__main__':main()
