"""Audit submitted inputs without modifying the submitted deck."""
import csv
from collections import Counter
from pathlib import Path
from validate_deck import load_deck, validate

HERE = Path(__file__).resolve().parent


def audit():
    cards, zones = load_deck()
    validate()
    expected = {name: zone.lower() for zone in ('Commander', 'Maindeck')
                for name in zones[zone]}
    with (HERE / 'card_registry.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    counts = Counter(row['card'] for row in rows)
    issues = []
    for name in sorted(set(expected) | set(counts)):
        if name not in expected or counts[name] != 1:
            issues.append('Registry entry missing, extra or duplicated: ' + name)
        for row in rows:
            if row['card'] == name and name in expected and row['zone'] != expected[name]:
                issues.append('Registry zone mismatch: ' + name)
    faces = {}
    for name, card in cards.items():
        layout = card.get('layout', 'normal')
        if layout in ('modal_dfc', 'transform', 'split'):
            parts = card.get('card_faces', [])
            if len(parts) != 2 or any(not p.get('name') or not p.get('type_line') for p in parts):
                issues.append('Incomplete faces: ' + name)
            faces[name] = layout
    return dict(ready=not issues, issues=issues,
                zones={k: len(v) for k, v in zones.items()},
                basic_counts={n: count for n, count in Counter(zones['Maindeck']).items()
                              if 'Basic Land' in cards[n]['type_line']},
                faces=faces)


if __name__ == '__main__':
    import json
    result = audit()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result['ready'] else 1)
