"""Fail closed until the Zurgo adapter and card validations exist."""
import json
from pathlib import Path
from validate_deck import validate

ROOT = Path(__file__).resolve().parents[2]


def readiness(bracket):
    if bracket not in ('B3', 'B4'): raise ValueError(bracket)
    zones = validate()
    registry = json.loads((ROOT / 'tools/card_rules_registry.json').read_text())['cards']
    names = set(zones['Commander'] + zones['Maindeck'])
    # Existing registry entries refer to their original pilot. They do not
    # establish that a different pilot executes those rules.
    return dict(bracket=bracket, ready=False, unique_cards=len(names),
                shared_registry_entries=len(names & set(registry)),
                blockers=['No validated Zurgo game adapter',
                          'No per-card Zurgo integration validation'])


if __name__ == '__main__':
    for bracket in ('B3', 'B4'):
        print(json.dumps(readiness(bracket)))
    raise SystemExit(1)
