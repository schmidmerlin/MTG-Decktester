"""Check review coverage against the submitted snapshot. Optional live Oracle check."""
import argparse
import csv
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
FIELDS = ('name', 'mana_cost', 'type_line', 'oracle_text', 'power', 'toughness')


def digest(card):
    data = {k: card.get(k) for k in FIELDS}
    data['faces'] = [{k: face.get(k) for k in FIELDS} for face in card.get('card_faces', [])]
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def check(online=False):
    from .review_tests import ReviewTests
    cards = json.loads((HERE / 'cards.json').read_text())
    with (HERE / 'review_cards.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(cards) or {r['card'] for r in rows} != set(cards):
        raise ValueError('Review must cover each submitted card exactly once')
    for row in rows:
        name = row['card']
        if digest(cards[name]) != row['oracle_sha256']:
            raise ValueError('Snapshot changed: ' + name)
        if row['test'] and not callable(getattr(ReviewTests, row['test'], None)):
            raise ValueError('Missing test: ' + row['test'])
        if online:
            url = 'https://api.scryfall.com/cards/named?' + urllib.parse.urlencode({'exact': name})
            req = urllib.request.Request(url, headers={
                'User-Agent': 'MTGDecktester/1.0', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=30) as response:
                live = json.load(response)
            if digest(live) != row['oracle_sha256']:
                raise ValueError('Live Oracle changed: ' + name)
            time.sleep(0.13)
    return len(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--online', action='store_true', help='Compare with live Scryfall Oracle')
    args = parser.parse_args()
    print(f'{check(args.online)} cards checked')
