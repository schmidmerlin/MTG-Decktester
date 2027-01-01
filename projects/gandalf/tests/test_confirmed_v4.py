import hashlib
import json
import unittest
from projects.gandalf.audit import HERE
from projects.gandalf.run_confirmed_v3 import main_deck
from projects.gandalf.pool_review import legal_deck


class ConfirmedV4Tests(unittest.TestCase):
    def test_only_approved_swaps(self):
        folder = HERE / 'confirmed_v4'
        manifest = json.loads((folder / 'manifest.json').read_text())
        text = (folder / 'deck.txt').read_text()
        main = [line[2:] for line in text.splitlines()
                if line.startswith('1 ') and line != '1 Gandalf, Party Guest']
        swaps = manifest['confirmed_swaps']
        self.assertEqual(swaps, {'Spark Double': 'Sakashima the Impostor',
                                 'Distant Melody': 'Intuition'})
        self.assertEqual(main, [swaps.get(n, n) for n in main_deck()])
        self.assertTrue(legal_deck(main))
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), manifest['deck_sha256'])
