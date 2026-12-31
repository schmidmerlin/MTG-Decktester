import unittest
from projects.gandalf.tests.test_card_paths import fixture
from projects.gandalf.rules import GANDALF
from projects.gandalf.report import aggregate
from pathlib import Path
from tempfile import TemporaryDirectory
import json


class ExtendedPaths(unittest.TestCase):
    def test_paradigm_exiles_and_casts_at_main(self):
        t = fixture()
        t.hand = ["Improvisation Capstone"]
        t.library = ["Island"] * 8 + ["Arcane Signet", "Stock Up"]
        self.assertTrue(t.cast_from_hand("Improvisation Capstone", free=True))
        t.resolve_gandalf_triggers()
        self.assertTrue(t.paradigm)
        self.assertIn("Improvisation Capstone", t.exile)
        self.assertTrue(any(t.permanent_name(p) == "Arcane Signet" for p in t.pieces(0)))
        self.assertTrue(any(e["event"] == "cast" and e.get("card") == "Stock Up" for e in t.log))
        self.assertTrue(t.cast_permitted_copy("Improvisation Capstone"))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.exile.count("Improvisation Capstone"), 1)

    def test_swat_free_only_with_commander(self):
        for commander in (False, True):
            with self.subTest(commander=commander):
                t = fixture()
                p = t.put(GANDALF, commander=commander)
                p.commander = commander
                target = t.add(1, "unit", 5, 5)
                t.hand = ["Deflecting Swat"]
                self.assertTrue(t.intercept(1, "removal", [p]))
                self.assertIsNone(t.owner(target))
                event = next(e for e in t.log if e["event"] == "cast" and e["card"] == "Deflecting Swat")
                self.assertEqual(event["free"], commander)

    def test_extra_turns_are_queued(self):
        for n, count in (("Time Warp", 1), ("Time Stretch", 2), ("Nexus of Fate", 1)):
            with self.subTest(card=n):
                t = fixture()
                t.hand = [n]
                self.assertTrue(t.cast_from_hand(n, free=True))
                t.resolve_gandalf_triggers()
                self.assertEqual(t.extra_turns, [0] * count)

    def test_metrics_count_once_and_exclude_selection_and_limits(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "games.jsonl"
            events = [
                dict(event="access", card="Stock Up", source="turn", source_kind="natural", own_turn=4),
                dict(event="access", card="Stock Up", source="turn", source_kind="natural", own_turn=5),
                dict(event="access", card="Island", source="tutor", source_kind="tutor", own_turn=2),
                dict(event="cast", card="Stock Up"), dict(event="cast", card="Stock Up")]
            p.write_text("\n".join(json.dumps(x) for x in [
                dict(outcome="win", events=events), dict(outcome="limit", events=events)]))
            _, stats, outcomes = aggregate(p)
            self.assertEqual(stats["Stock Up"]["drawn"], [1, 1])
            self.assertEqual(stats["Stock Up"]["t4"], [1, 1])
            self.assertEqual(stats["Stock Up"]["played"], [1, 1])
            self.assertEqual(stats["Island"]["drawn"], [0, 0])
            self.assertEqual(outcomes["limit"], 1)

    def test_cost_reducers_and_second_spell(self):
        t = fixture()
        t.put("Baral, Chief of Compliance")
        t.put("Alisaie Leveilleur")
        self.assertEqual(t.spell_reduction("Stock Up"), 1)
        t.cast_this_turn = ["Island"]  # one spell has been cast
        # Alisaie's discount is applied when paying for the second spell.
        t.hand = ["Stock Up"]
        self.assertTrue(t.cast_from_hand("Stock Up"))
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.cast_this_turn), 2)

    def test_raff_anthem_and_stenn_discount(self):
        t = fixture()
        p = t.put("Raff, Weatherlight Stalwart")
        t.put(GANDALF)
        self.assertTrue(t.activate_rapp(p))
        t.resolve_gandalf_triggers()
        self.assertTrue(all("vigilance" in q.traits for q in t.units(0)))
        stenn = t.put("Stenn, Paranoid Partisan")
        t.on_enter(stenn)
        self.assertEqual(t.spell_reduction("Frantic Search"), 1)

    def test_second_draw_tokens(self):
        for name in ("Alandra, Sky Dreamer", "Minn, Wily Illusionist"):
            with self.subTest(card=name):
                t = fixture()
                t.put(name)
                t.draw("test")
                t.draw("test")
                t.resolve_gandalf_triggers()
                self.assertTrue(any(p.token for p in t.pieces(0)))

    def test_flashback_permission_moves_card_to_exile(self):
        t = fixture()
        t.graveyard = ["Stock Up"]
        t.hand = ["Flashback"]
        self.assertTrue(t.cast_from_hand("Flashback", free=True))
        t.resolve_gandalf_triggers()
        self.assertEqual(t.flashback_until_end, "Stock Up")
        t.play_main(land=False)
        self.assertIn("Stock Up", t.exile)
        self.assertNotIn("Stock Up", t.graveyard)

    def test_adventure_permissions_and_gandalf(self):
        t = fixture()
        t.put(GANDALF)
        t.hand = ["Gandalf, Goblins' Bane"]
        t.policy = lambda legal, limit: "Flameshape" if "Flameshape" in legal else None
        t.queue_gandalf_combat(0)
        t.resolve_gandalf_triggers()
        self.assertIn("Gandalf, Goblins' Bane", t.adventure_exile)
        self.assertEqual(len(t.flameshape_exile), 2)
        self.assertTrue(t.cast_permanent("Gandalf, Goblins' Bane"))
        t.resolve_gandalf_triggers()
        self.assertNotIn("Gandalf, Goblins' Bane", t.exile)

    def test_gleam_mills_and_returns_spells(self):
        t = fixture()
        t.hand = ["Glamdring, Foe-hammer"]
        t.library = ["Island"] * 8 + ["Stock Up", "Arcane Signet"]
        self.assertTrue(t.cast_adventure("Glamdring, Foe-hammer", free=True))
        t.resolve_gandalf_triggers()
        self.assertIn("Stock Up", t.hand)
        self.assertIn("Arcane Signet", t.graveyard)
        self.assertIn("Glamdring, Foe-hammer", t.adventure_exile)
