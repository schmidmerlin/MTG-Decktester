"""Deterministic behaviour checks on the Gandalf Lab game path."""
import unittest
from projects.gandalf.playable import GandalfPilot
from projects.gandalf.run_b3 import deck
from projects.gandalf.rules import GANDALF, spell_type, Pending
from projects.gandalf.spell_policy import COUNTERS


def fixture():
    t = GandalfPilot(seed=24)
    t.initialize_effects()
    t.library = ["Island"] * 25 + ["Frantic Search", "Arcane Signet", "Stock Up", "Plains", "Mountain", "Swords to Plowshares"]
    t.fixture_library = t.library
    t.playable_exile = []
    t.command = True
    t.command_casts = 0
    t.land_dropped = False
    t.phase = "main"
    t.players[0].turns = 3
    t.mana_pool = list("WURC" * 20)
    return t


class CardPaths(unittest.TestCase):
    def test_land_paths(self):
        t0 = fixture()
        names = [n for n in deck()["Maindeck"] if "Land" in spell_type(t0.data[n]).split()]
        for n in names:
            with self.subTest(card=n):
                t = fixture()
                if n == "Reflecting Pool":
                    t.play_land_face("Island")
                self.assertTrue(t.play_land_face(n, pay_life=True, chosen_type="Wizard"))
                self.assertTrue(t.own_lands())
                if t.own_lands()[0].tapped:
                    t.own_lands()[0].tapped = False
                # Fetches become a real land, and every land can produce mana
                # or has a conditional mana ability.
                self.assertTrue(t.land_sources(), n)

    def test_permanent_cast_paths(self):
        t0 = fixture()
        names = [GANDALF] + deck()["Maindeck"] + deck()["Testboard"]
        for n in names:
            typ = set(spell_type(t0.data[n]).split())
            if typ & {"Land", "Instant", "Sorcery"}:
                continue
            with self.subTest(card=n):
                t = fixture()
                if n != GANDALF:
                    t.hand.append(n)
                if n == "Ashling, Rekindled":
                    t.hand.append("Island")
                self.assertTrue(t.cast_permanent(n, command=n == GANDALF))
                t.resolve_gandalf_triggers()
                self.assertTrue(any(t.permanent_name(p) == n for p in t.pieces(0)))
                if n == "Spellseeker":
                    self.assertTrue(any(e["event"] == "access" and e.get("source") == "tutor"
                                        for e in t.log))
                if n == "Ashling, Rekindled":
                    self.assertTrue(any(e["event"] == "access" for e in t.log))

    def test_cast_trigger_paths(self):
        cases = {
            "Adeliz, the Cinder Wind": "power", "Alania, Divergent Storm": "copy",
            "Archmage Emeritus": "draw", "Archmage of Runes": "draw",
            "Balmor, Battlemage Captain": "trample", "Double Vision": "copy",
            "Gandalf, Goblins' Bane": "damage", "Jeskai Ascendancy": "pump",
            "Jori En, Ruin Diver": "draw", "Niv-Mizzet, Parun": "draw",
            "Storm-Kiln Artist": "treasure", "Veyran, Voice of Duality": "power",
            "Vivi Ornitier": "counter", "Vraska, Soul of Stone": "sculpture",
            "Whirlwind of Thought": "draw", "Talrand, Sky Summoner": "drake",
            "Kykar, Wind's Fury": "spirit", "Kykar, Zephyr Awakener": "spirit",
            "Hermes, Overseer of Elpis": "bird",
        }
        for n, expected in cases.items():
            with self.subTest(card=n):
                t = fixture()
                p = t.put(n)
                t.put(GANDALF)
                if n == "Jori En, Ruin Diver":
                    t.cast_this_turn = ["Stock Up"]
                old_power = p.power
                old_life = t.players[1].life
                t.hand = ["Frantic Search"]
                self.assertTrue(t.cast_from_hand("Frantic Search", free=True))
                t.resolve_gandalf_triggers()
                if expected == "power":
                    self.assertGreater(p.power, old_power)
                elif expected == "copy":
                    self.assertTrue(any(e["event"] == "copy_spell" for e in t.log))
                elif expected == "draw":
                    self.assertTrue(any(e["event"] == "access" and e.get("source") != "Frantic Search"
                                        for e in t.log))
                elif expected == "trample":
                    self.assertIn("trample", p.traits)
                elif expected == "damage":
                    self.assertLess(t.players[1].life, old_life)
                elif expected == "pump":
                    self.assertGreater(t.units(0)[0].power, 3)
                elif expected == "counter":
                    self.assertEqual(getattr(p, "plus_counters", 0), 1)
                else:
                    self.assertTrue(any(q.token for q in t.pieces(0)), expected)

    def test_trigger_multipliers_and_legendary_count(self):
        for n in ("Harmonic Prodigy", "Roaming Throne"):
            with self.subTest(card=n):
                t = fixture()
                t.put(GANDALF)
                t.put(n, chosen_type="Wizard" if n == "Roaming Throne" else None)
                t.queue_gandalf_combat(0)
                self.assertEqual(len(t.pending_gandalf), 2)
        t = fixture()
        t.put(GANDALF)
        t.put("Veyran, Voice of Duality")
        t.put("Harmonic Prodigy")
        t.put("Archmage Emeritus")
        t.hand = ["Frantic Search"]
        t.cast_from_hand("Frantic Search", free=True)
        t.resolve_gandalf_triggers()
        self.assertEqual(sum(e["event"] == "ability_trigger" and e.get("card") == "Archmage Emeritus"
                             for e in t.log), 3)

    def test_activation_paths(self):
        t = fixture()
        azami = t.put("Azami, Lady of Scrolls")
        self.assertTrue(t.activate_azami(azami, azami))
        t.resolve_gandalf_triggers()
        self.assertEqual(len(t.hand), 1)
        kitsa = t.put("Kitsa, Otterball Elite")
        kitsa.entered = 0
        self.assertTrue(t.activate_kitsa_loot(kitsa))
        t.resolve_gandalf_triggers()
        self.assertTrue(kitsa.tapped)
        kaza = t.put("Kaza, Roil Chaser")
        self.assertTrue(t.activate_kaza(kaza))
        self.assertGreater(t.spell_reduction("Frantic Search"), 0)
        for name in ("Glamdring, Foe-hammer", "Wizard's Staff"):
            gear = t.put(name)
            self.assertTrue(t.equip_wizard_gear(gear, azami))
            self.assertEqual(gear.attached_to, azami.uid)
        relic = t.put("Relic of Legends")
        kaza.tapped = False
        self.assertTrue(t.activate_relic_legend(relic, kaza, "U"))
        self.assertTrue(kaza.tapped)

    def test_gogo_and_kitsa_require_legal_targets(self):
        t = fixture()
        g = t.put(GANDALF)
        gogo = t.put("Gogo, Master of Mimicry")
        gogo.entered = 0
        t.queue_gandalf_combat(0)
        self.assertTrue(t.activate_gogo(gogo, t.pending_gandalf[0], 1))
        t.resolve_gandalf_triggers()
        kitsa = t.put("Kitsa, Otterball Elite")
        kitsa.entered = 0
        self.assertFalse(t.activate_kitsa_copy(kitsa, Pending("not a spell", lambda: None)))

    def test_counter_paths(self):
        for n in COUNTERS:
            with self.subTest(card=n):
                t = fixture()
                t.hand = [n]
                t.sync_mana_count()
                self.assertTrue(t.answer(0, "counter", "spell"))
                self.assertIn(n, t.graveyard)
                self.assertNotIn(n, t.hand)
        t = fixture()
        t.hand = ["Swan Song"]
        self.assertFalse(t.answer(0, "counter", "commander"))

    def test_remove_response_paths(self):
        for n in ("Path to Exile", "Swords to Plowshares"):
            t = fixture()
            p = t.add(1, "unit", 5, 5)
            t.hand = [n]
            self.assertTrue(t.respond_remove(0, p, "test"))
            self.assertIsNone(t.owner(p))
            self.assertIn(n, t.graveyard)

    def test_spell_resolution_paths(self):
        cases = [
            "Big Score", "Blasphemous Act", "Distant Melody", "Flame of Anor",
            "Frantic Search", "Harmonized Crescendo", "Improvisation Capstone",
            "Jeska's Will", "Mizzix's Mastery", "Mystical Tutor", "Olórin's Searing Light",
            "Path to Exile", "Raise the Palisade", "Sea Gate Restoration", "Sink into Stupor",
            "Stock Up", "Swords to Plowshares", "Unexpected Windfall",
            "Urza's Ruinous Blast", "Valakut Awakening", "Akroma's Will",
            "Approach of the Second Sun", "Boros Charm", "Brainstorm", "Capture of Jingzhou",
            "Flashback", "Full Throttle", "Inspired Ultimatum", "Insurrection",
            "Karn's Temporal Sundering", "Mnemonic Deluge", "Multiversal Incursion",
            "Nexus of Fate", "Recurring Insight", "Solve the Equation", "Step Through",
            "Surge to Victory", "Taunt from the Rampart", "Teferi's Protection",
            "Temporal Manipulation", "Time Stretch", "Time Warp", "Windfall", "World at War",
        ]
        for n in cases:
            with self.subTest(card=n):
                t = fixture()
                t.put(GANDALF, commander=True)
                t.put("Balmor, Battlemage Captain")
                for i in range(1, 4):
                    t.add(i, "unit", 5, 5)
                    t.players[i].stock = 5
                t.graveyard = ["Frantic Search", "Stock Up"]
                t.hand = [n, "Island", "Arcane Signet"]
                before = len(t.log)
                self.assertTrue(t.cast_from_hand(n, free=True), n)
                t.resolve_gandalf_triggers()
                self.assertTrue(any(e["event"] == "resolution" and e.get("card") == n
                                    and e["success"] for e in t.log[before:]), n)
                if n in ("Time Warp", "Temporal Manipulation", "Capture of Jingzhou", "Nexus of Fate"):
                    self.assertEqual(t.extra_turns, [0])
                elif n == "Time Stretch":
                    self.assertEqual(t.extra_turns, [0, 0])
                elif n in ("Path to Exile", "Swords to Plowshares"):
                    self.assertEqual(len([p for p in t.units() if t.owner(p)]), 2)
                elif n == "Blasphemous Act":
                    self.assertFalse(t.units())
                elif n == "Mystical Tutor":
                    self.assertIn("Instant", spell_type(t.data[t.library[-1]]))
                elif n == "Distant Melody":
                    self.assertTrue(any(e["event"] == "access" and e.get("source") == n for e in t.log))
                elif n == "Urza's Ruinous Blast":
                    self.assertEqual(len(t.units()), 2)
                elif n == "Sea Gate Restoration":
                    self.assertTrue(t.no_max_hand)
                elif n == "Full Throttle":
                    self.assertEqual(t.extra_combats, 2)
                elif n == "Windfall":
                    self.assertEqual(len(t.hand), 5)
                elif n == "Insurrection":
                    self.assertEqual(len(t.units(0)), 5)
                elif n == "Approach of the Second Sun":
                    self.assertEqual(t.library[-7], n)
                elif n == "Teferi's Protection":
                    self.assertTrue(all(p.phased for p in t.players[0].board))
                elif n in ("Big Score", "Unexpected Windfall"):
                    self.assertEqual(len(t.pieces(0, "mana_rock")), 2)
