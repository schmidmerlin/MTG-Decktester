"""Deterministic tests using the actual Zurgo B4 pilot."""
import json
import unittest
from pathlib import Path
from projects.zurgo import run_current_main_n500 as base
from projects.zurgo.new_combat_rules import NewCombatPilot
from projects.zurgo.sideboard_path_tests import mana, permanent

HERE = Path(__file__).parent
EXTRA = json.loads((HERE/'new_combat_candidates.json').read_text())


def table(*names):
    base.init()
    engine = base.gc.engine
    engine.DATA.update(json.loads((HERE/'randomswap_candidates.json').read_text()))
    engine.DATA.update(EXTRA)
    original = json.loads((HERE/'results/2027-01-02-b4-zulaport-baseline-n1000/manifest.json').read_text())['deck']
    deck = list(names) + [n for n in original if n not in names][:99-len(names)]
    t = NewCombatPilot(['pilot','board','control','board'], 711, engine.b4.High.default_config())
    t.setup()
    t.prepare_sideboard(engine.DATA, [engine.COMMANDER,*deck])
    t.hand = []
    t.active = 0
    t.phase = 'main'
    t.players[0].turns = 4
    for p in t.players[1:]:
        p.answers.clear()
    return t


class NewCombatTests(unittest.TestCase):
    def test_lotho_second_spell_including_before_entry_and_reset(self):
        t = table('Lotho, Corrupt Shirriff')
        t.counter_development(1, 'unit')
        permanent(t, 'Lotho, Corrupt Shirriff')
        before = t.players[0].life
        t.counter_development(1, 'spell')
        self.assertEqual(t.players[0].life, before-1)
        t.counter_development(1, 'unit')
        self.assertEqual(t.players[0].life, before-1)
        t.reset_turn()
        t.counter_development(2, 'unit')
        t.counter_development(2, 'unit')
        self.assertEqual(t.players[0].life, before-2)

    def test_alliance_attack_and_activation(self):
        t = table('Chivalric Alliance')
        permanent(t, 'Chivalric Alliance')
        a, b = t.token('Warrior', 1, 1, amount=2)
        before = len(t.hand)
        t.after_attackers(0, [(a,1),(b,2)])
        self.assertEqual(len(t.hand), before+1)
        t.hand.append(next(k for k in t.library if t.cards[k]['kind']=='land'))
        mana(t)
        t.activate_alliance()
        self.assertTrue(any('Knight' in getattr(x,'subtypes',()) and 'vigilance' in x.traits for x in t.units(0)))

    def test_bitterbloom_only_own_upkeep(self):
        t = table('Bitterbloom Bearer')
        permanent(t, 'Bitterbloom Bearer')
        life = t.players[0].life
        t.active = 1
        t.sideboard_upkeep()
        self.assertEqual(t.players[0].life, life)
        t.active = 0
        t.sideboard_upkeep()
        self.assertEqual(t.players[0].life, life-1)
        self.assertTrue(any('Faerie' in getattr(x,'subtypes',()) and 'flying' in x.traits for x in t.units(0)))

    def test_hexing_uncounterable_and_ward_not_wipe(self):
        t = table('Hexing Squelcher')
        permanent(t, 'Hexing Squelcher')
        x = t.token('Warrior', 1, 1)[0]
        t.players[1].life = 2
        self.assertTrue(t.intercept(1, 'removal', [x]))
        self.assertEqual(t.players[1].life, 2)
        t.players[1].life = 10
        t.intercept(1, 'removal', [x])
        self.assertEqual(t.players[1].life, 8)
        t.intercept(1, 'wipe', [x])
        self.assertEqual(t.players[1].life, 8)
        t.players[1].answers['counter'] = 1
        self.assertFalse(t.counter_development(0, 'commander'))
        self.assertEqual(t.players[1].answers['counter'], 1)

    def test_rollick_free_only_with_commander(self):
        t = table('Deadly Rollick')
        self.assertFalse(t.pay_spell('Deadly Rollick','{3}{B}','test'))
        cmd = t.cmd
        mana(t)
        self.assertTrue(t.cast_action(cmd))
        target = t.add(1, 'unit', 3, 3)
        t.hand.append('Deadly Rollick#1')
        self.assertTrue(t.cast_action('Deadly Rollick#1', target=target))
        self.assertIsNone(t.owner(target))

    def test_bitterbloom_casts_at_opponent_end_step(self):
        t = table('Bitterbloom Bearer')
        mana(t)
        t.hand.append('Bitterbloom Bearer#1')
        self.assertFalse(t.allow_main_cast('Bitterbloom Bearer'))
        t.active = 1
        t.finish()
        self.assertTrue(any(t.name(x) == 'Bitterbloom Bearer' for x in t.units(0)))

    def test_hexing_itself_cannot_be_countered(self):
        t = table('Hexing Squelcher')
        mana(t)
        t.players[1].answers['counter'] = 1
        t.hand.append('Hexing Squelcher#1')
        self.assertTrue(t.cast_action('Hexing Squelcher#1'))
        self.assertEqual(t.players[1].answers['counter'], 1)


if __name__ == '__main__':
    unittest.main()
