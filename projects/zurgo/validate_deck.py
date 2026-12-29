"""Validate the submitted list against the saved Scryfall oracle snapshot."""
from collections import Counter
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent

def load_deck():
    cards = json.loads((HERE / 'cards.json').read_text())
    aliases = {n.split(' // ')[0]: n for n in cards if ' // ' in n}
    aliases["Dollmaker's Shop/Porcelain Gallery"] = "Dollmaker's Shop // Porcelain Gallery"
    zones = {k: [] for k in ('Commander', 'Maindeck', 'Testboard', 'Excluded')}
    zone = None
    for line in (HERE / 'deck.txt').read_text().splitlines():
        if not line.strip():
            continue
        if line.startswith('['):
            zone = line.strip('[]')
            if zone not in zones: raise ValueError(zone)
        else:
            quantity, name = line.split(' ', 1)
            name = aliases.get(name, name)
            # The exploratory board has its own Oracle snapshot. It is
            # validated by sideboard_preflight, independently of the list.
            if zone in ('Commander', 'Maindeck') and name not in cards:
                raise ValueError('Unknown card: ' + name)
            zones[zone].extend([name] * int(quantity))
    return cards, zones

def validate():
    cards, zones = load_deck()
    if len(zones['Commander']) != 1 or len(zones['Maindeck']) != 99:
        raise ValueError('Expected one commander and 99 library cards')
    commander = cards[zones['Commander'][0]]
    if 'Legendary' not in commander['type_line'] or 'Creature' not in commander['type_line']:
        raise ValueError('Invalid commander')
    identity = set(commander['color_identity'])
    for name, count in Counter(zones['Maindeck']).items():
        card = cards[name]
        if count > 1 and 'Basic Land' not in card['type_line']:
            raise ValueError('Duplicate: ' + name)
        if not set(card['color_identity']) <= identity:
            raise ValueError('Color identity: ' + name)
    return zones

if __name__ == '__main__':
    print({k: len(v) for k, v in validate().items()})
