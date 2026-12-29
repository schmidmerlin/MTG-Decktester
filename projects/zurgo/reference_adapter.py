"""Fail-closed Zurgo entry point until the full game driver is integrated."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def prepare(root, zones):
    sys.path.insert(0, str(HERE))
    tools = str(Path(root) / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from audit_inputs import audit
    from validate_deck import validate
    from pool_readiness import check_pool
    inputs = audit()
    selected = validate()
    cards, _ = __import__('validate_deck').load_deck()
    aliases = {c['card_faces'][0]['name']: n for n, c in cards.items()
               if c.get('card_faces')}
    aliases["Dollmaker's Shop/Porcelain Gallery"] = "Dollmaker's Shop // Porcelain Gallery"
    from collections import Counter
    supplied = Counter(aliases.get(n, n) for n in zones['Maindeck'])
    if zones['Commander'] != selected['Commander'] or supplied != Counter(selected['Maindeck']):
        return dict(ready=False, reason='Unexpected submitted deck')
    pool = selected['Commander'] + selected['Maindeck']
    rules = check_pool(root, pool, ['tools/card_rules_registry.json',
                                  'projects/zurgo/pilot_validation.json'])
    return dict(ready=False, inputs=inputs, rules=rules,
                reason='Zurgo casting, combat and opponent driver are not integrated')


def task(job):
    raise RuntimeError('Zurgo simulation is disabled until the full pilot passes preflight')
