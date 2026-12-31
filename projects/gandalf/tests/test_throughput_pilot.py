import unittest
from projects.gandalf.throughput_pilot import ThroughputPilot
from projects.gandalf.rules import GANDALF
from projects.gandalf.tests.test_pool_cards import fixture


def pilot():
    f = fixture()
    t = ThroughputPilot(seed=24)
    t.initialize_effects()
    t.library = list(f.library)
    t.fixture_library = t.library
    t.playable_exile = []
    t.command, t.command_casts, t.land_dropped = True, 0, False
    t.phase = "main"
    t.players[0].turns = 3
    t.mana_pool = list("WURC" * 20)
    return t


class ThroughputTests(unittest.TestCase):
    def cast(self, t, key):
        t.hand.append(key)
        self.assertTrue(t.cast_from_hand(key, free=True))
        t.resolve_gandalf_triggers()

    def test_flow_state_threshold(self):
        t = pilot()
        t.graveyard = ["Stock Up", "Frantic Search"]
        t.library = ["Island", "Balmor, Battlemage Captain", "Stock Up"]
        t.fixture_library = t.library
        self.cast(t, "Flow State")
        self.assertEqual(len(t.hand), 2)
        self.assertEqual(len(t.library), 1)

    def test_flow_state_without_mastery(self):
        t = pilot()
        t.graveyard = []
        self.cast(t, "Flow State")
        self.assertEqual(len(t.hand), 1)

    def test_iteration_exile_expires(self):
        t = pilot()
        self.cast(t, "Expressive Iteration")
        self.assertEqual(len(t.hand), 1)
        self.assertEqual(len(t.playable_exile), 1)
        self.assertIn(t.playable_exile[0], t.exile)
        t.cleanup_effects()
        self.assertFalse(t.playable_exile)

    def test_irenicus_copies_without_legend_and_flying(self):
        t = pilot()
        t.put(GANDALF, commander=True)
        self.cast(t, "Irenicus's Vile Duplication")
        self.assertEqual(t.wizard_count(legendary=True), 1)
        self.assertEqual(t.wizard_count(), 2)
        self.assertTrue(any(p.token and "flying" in p.traits for p in t.units(0)))

    def test_quantum_rebound_only_from_hand(self):
        t = pilot()
        t.put(GANDALF, commander=True)
        self.cast(t, "Quantum Misalignment")
        self.assertIn("Quantum Misalignment", t.rebound)
        self.assertIn("Quantum Misalignment", t.exile)
        self.assertEqual(t.wizard_count(legendary=True), 1)

    def test_clones_and_iconoclast(self):
        for name, legends in (("Spark Double", 1), ("Sakashima the Impostor", 2)):
            t = pilot()
            t.put(GANDALF, commander=True)
            t.hand = [name]
            self.assertTrue(t.cast_permanent(name, free=True))
            t.resolve_gandalf_triggers()
            self.assertEqual(t.wizard_count(legendary=True), legends)
            self.assertEqual(t.wizard_count(), 2)
        t = pilot()
        t.put("Third Path Iconoclast")
        self.cast(t, "Stock Up")
        self.assertTrue(any("artifact" in p.card_types and p.token for p in t.units(0)))
