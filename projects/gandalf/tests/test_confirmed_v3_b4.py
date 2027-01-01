import json
import unittest
from projects.gandalf.audit import HERE
from projects.gandalf.alpha_pilot import AlphaPilot
from projects.gandalf.run_confirmed_v3 import main_deck, SEED
from projects.gandalf.run_confirmed_v3_b4 import ConfirmedV3B4, game


class ConfirmedV3B4Tests(unittest.TestCase):
    def test_same_deck_as_b3(self):
        manifest = json.loads((HERE/'results/confirmed-v3-b3-n1000/manifest.json').read_text())
        self.assertEqual(main_deck(), manifest['deck'])
        self.assertEqual(len(main_deck()), 99)

    def test_alpha_pilot_and_repeatable_game(self):
        self.assertTrue(issubclass(ConfirmedV3B4, AlphaPilot))
        a = game(SEED, 0, main_deck())
        self.assertEqual(a, game(SEED, 0, main_deck()))
        self.assertIn(a['outcome'], ('win','loss','draw','limit'))

    def test_b4_seats(self):
        import b4
        t = ConfirmedV3B4(['pilot', *[b4.plan(SEED, i)['kind'] for i in range(3)]],
                           seed=SEED, config=b4.High.default_config())
        t.setup()
        t.load_deck(main_deck())
        self.assertEqual(set(t.plans), {1,2,3})
        t.round=1
        t.begin_round()
        t.start(1)
        self.assertEqual(t.players[1].turns, 1)
