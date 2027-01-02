"""Game-path tests for the experimental Warren timing policy."""
import unittest
from . import run_current_main_n500 as base
from .warren_timing_policy import WarrenTimingPilot, WARREN
from .full_tests import mana


def table():
    base.init()
    e = base.gc.engine
    t = WarrenTimingPilot(['pilot', 'board', 'control', 'board'], 710,
                           e.b4.High.default_config())
    t.setup()
    cfg = __import__('json').loads(base.BASE.read_text())
    t.prepare_sideboard(e.DATA, [e.COMMANDER, *cfg['maindeck']])
    t.hand = []
    t.library = ['Mountain#1'] * 30
    t.active = 0
    t.phase = 'main'
    t.zones.move(t.cmd, 'exile')
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


class TimingTests(unittest.TestCase):
    def test_wait_for_other_plays_without_refund(self):
        t = table()
        options = [(5, WARREN+'#1', 0, 0), (4, 'Blood Artist#1', 0, 0)]
        self.assertEqual(t.filter_main_options(options), options[1:])
        self.assertEqual(t.filter_main_options(options[:1]), options[:1])

    def test_refund_is_paid_with_real_tokens_and_life(self):
        t = table()
        mana(t, 2)
        t.hand = [WARREN+'#1', 'Blood Artist#1']
        tokens = [t.token('Soldier', 1, 1)[0] for _ in range(3)]
        options = [(5, WARREN+'#1', 0, 0), (4, 'Blood Artist#1', 0, 0)]
        self.assertEqual(t.filter_main_options(options), options)
        life = t.players[0].life
        self.assertTrue(t.cast_action(WARREN+'#1'))
        self.assertEqual(t.players[0].life, life-3)
        self.assertTrue(all(t.owner(x) is None for x in tokens))
        self.assertEqual(sum(t.name(x)=='@Treasure' for x in t.players[0].board), 3)
        self.assertEqual(t.warren_metrics['full_refunds'], 1)

    def test_no_refund_using_attacking_tokens_or_low_life(self):
        t = table()
        tokens = [t.token('Soldier', 1, 1)[0] for _ in range(3)]
        t.attacking[tokens[0].uid] = 1
        self.assertEqual(len(t.refund_victims()), 2)
        t.players[0].life = 6
        self.assertEqual(t.refund_victims(), [])

    def test_actual_main_path_defers_then_plays_other_card(self):
        t = table()
        mana(t, 2)
        t.hand = [WARREN+'#1', 'Blood Artist#1']
        t.play_main(allow_land=False)
        casts = [e['card'] for e in t.log if e['event']=='cast']
        self.assertEqual(casts[:2], ['Blood Artist#1', WARREN+'#1'])


if __name__ == '__main__':
    unittest.main()
