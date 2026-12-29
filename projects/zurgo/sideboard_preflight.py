"""Validate the exploratory pool without treating Oracle data as implementation."""
import csv
import json
from pathlib import Path

from .validate_deck import validate

HERE = Path(__file__).parent

# Add a card only after its rules, pilot use and game-path tests pass.
# Values identify the focused test(s) providing that evidence.
VERIFIED = {}


def read_section(path, start, end=None):
    text = path.read_text(encoding='utf8').split(start, 1)[1]
    if end:
        text = text.split(end, 1)[0]
    result = []
    for line in text.splitlines():
        if not line.strip():
            continue
        quantity, name = line.split(' ', 1)
        if quantity != '1':
            raise ValueError('Expected singleton candidate: ' + name)
        result.append(name)
    return result


def load_pool():
    zones = validate()
    board = read_section(HERE / 'deck.txt', '[Testboard]', '[Excluded]')
    lands = read_section(HERE / 'land_candidates.txt', '[Land Candidates]')
    data = json.loads((HERE / 'sideboard_cards.json').read_text(encoding='utf8'))
    commander = zones['Commander'][0]
    main_data = json.loads((HERE / 'cards.json').read_text(encoding='utf8'))
    identity = set(main_data[commander]['color_identity'])
    main_ids = {main_data[n]['oracle_id'] for n in zones['Commander'] + zones['Maindeck']}
    seen = set()
    for name in board + lands:
        if name not in data:
            raise ValueError('Missing Oracle snapshot: ' + name)
        card = data[name]
        oid = card['oracle_id']
        if oid in seen or oid in main_ids:
            raise ValueError('Duplicate Oracle identity: ' + name)
        seen.add(oid)
        if not set(card['color_identity']) <= identity:
            raise ValueError('Outside commander identity: ' + name)
        front_type = card['type_line'].split(' // ')[0]
        if ('Land' in front_type) != (name in lands):
            raise ValueError('Land section mismatch: ' + name)
    if set(data) != set(board + lands):
        raise ValueError('Snapshot and candidate lists differ')
    return zones, board, lands, data


def audit():
    zones, board, lands, data = load_pool()
    rows = []
    for name in board + lands:
        card = data[name]
        evidence = VERIFIED.get(name, '')
        rows.append({
            'card': name, 'oracle_name': card['name'],
            'section': 'testboard' if name in board else 'land_candidates',
            'type': card['type_line'], 'oracle_id': card['oracle_id'],
            'status': 'verified' if evidence else 'needs_game_path_validation',
            'evidence': evidence,
        })
    return rows


def require_ready(names):
    missing = sorted(set(names) - set(VERIFIED))
    if missing:
        raise ValueError('Unverified sideboard game paths: ' + ', '.join(missing))


def main():
    rows = audit()
    with (HERE / 'sideboard_review.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} candidates; {sum(r["status"] == "verified" for r in rows)} verified')


if __name__ == '__main__':
    main()
