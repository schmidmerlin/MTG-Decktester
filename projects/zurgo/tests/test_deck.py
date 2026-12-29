import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_deck import load_deck, validate

class DeckTests(unittest.TestCase):
    def test_legal(self):
        zones = validate()
        self.assertEqual(zones['Commander'], ['Zurgo Stormrender'])
        self.assertEqual(len(zones['Maindeck']), 99)
    def test_oracle_snapshot_complete(self):
        cards, zones = load_deck()
        for name in zones['Commander'] + zones['Maindeck']:
            c = cards[name]
            self.assertTrue(c.get('oracle_text') or any(f.get('oracle_text') for f in c.get('card_faces', [])), name)

if __name__ == '__main__': unittest.main()
