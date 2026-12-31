"""Executable Lab fixture for Gandalf's trigger and free casting.

This fixture deliberately supports only the explicitly listed spells. It is
not a full-deck simulator or a pool approval.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "baseline_v06/Lab"
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))
from pilot import Pilot
from core import Table
import b3
from .rules import GandalfRules, GANDALF, spell_type, free_cost, Pending, spell_face
from .spell_policy import SpellPolicy
from .land_pilot import LandPilot
from .audit import oracle


class DiagnosticTable(SpellPolicy, LandPilot, GandalfRules, Pilot, b3.Table):
    def __init__(self, profiles=None, seed=1, config=None):
        super().__init__(profiles or ["pilot", "aggro", "stompy", "control_combo"],
                         seed=seed, config=config)
        self.data = oracle()
        self.labels = {}
        self.hand, self.graveyard, self.exile = [], [], []
        self.init_gandalf_rules()
        self.policy = None
        self.cast_log = []
        self.mana_pool = []
        self.cast_this_turn = []
        self.copy_snapshots = {}
        self.next_spell_reduction = 0
        self.opponent_colors = set()
        self.opponent_land_count = 0

    def card_data(self, key):
        return self.data[key]

    def permanent_name(self, piece):
        return getattr(piece, "copy_name", self.labels.get(piece.uid, ""))

    def permanent_data(self, piece):
        return self.data.get(self.permanent_name(piece), {})

    def put(self, name, *, token=False, commander=False, chosen_type=None):
        d = self.data[name]
        typ = spell_type(d)
        kind = "unit" if "Creature" in typ else "land" if "Land" in typ else "engine"
        power = int(d.get("power", 0)) if str(d.get("power", "0")).isdigit() else 0
        tough = int(d.get("toughness", 0)) if str(d.get("toughness", "0")).isdigit() else 0
        traits = tuple(k.lower().replace("first strike", "first").replace("double strike", "double")
                       for k in d.get("keywords", ()) if k.lower() in
                       ("flying", "haste", "vigilance", "first strike", "double strike",
                        "trample", "lifelink", "deathtouch", "indestructible", "hexproof"))
        p = self.add(0, kind, power, tough, traits, commander=commander, token=token)
        p.card_types = {t.lower() for t in ("Creature", "Artifact", "Enchantment", "Land",
                                           "Planeswalker") if t in typ}
        self.labels[p.uid] = name
        p.chosen_type = chosen_type
        return p

    def choose_free_spell(self, legal, limit):
        return self.policy(legal, limit) if self.policy else super().choose_free_spell(legal, limit)

    def cast_from_hand(self, key, *, free=False, x=0):
        if key not in self.hand:
            raise ValueError("Card is not in hand")
        supported = {"Big Score", "Unexpected Windfall", "Frantic Search", "Stock Up",
                     "Flame of Anor", "Distant Melody", "Harmonized Crescendo",
                     "Path to Exile", "Swords to Plowshares", "Blasphemous Act",
                     "Sea Gate Restoration", "Valakut Awakening", "Jeskai Revelation",
                     "Urza's Ruinous Blast"}
        if key not in supported:
            raise NotImplementedError(key)
        plan = self.free_plan(key)
        if plan is None:
            return False
        discard = plan.discard
        if free:
            free_cost(self.data[key], x=x, additional=(("discard",) if discard else ()))
        elif "Sorcery" in spell_type(self.data[key]).split() and getattr(self, "phase", "") != "main":
            return False
        if not self.pay_cost(spell_face(self.data[key]).get("mana_cost", ""),
                             free=free, x=x, reduction=self.spell_reduction(key), card=key):
            return False
        self.next_spell_reduction = 0
        self.hand.remove(key)
        if discard:
            self.hand.remove(discard)
            self.graveyard.append(discard)
        self.cast_log.append(key)
        self.note("cast", card=key, free=free, additional=discard)
        # Spell goes on the stack before its cast triggers. Both resolve after
        # the Gandalf ability has finished resolving.
        self.pending_gandalf.append(Pending(key, lambda: self.resolve_fixture_spell(key, plan), kind="spell", copyable=False))
        self.queue_fixture_cast_triggers(key, plan)
        return True

    def queue_fixture_cast_triggers(self, key, plan):
        previous = len(self.cast_this_turn)
        typ = spell_type(self.data[key])
        category = "Instant" if "Instant" in typ.split() else "Sorcery"
        first_of_type = not any(category in spell_type(self.data[k]).split()
                                for k in self.cast_this_turn)
        self.cast_this_turn.append(key)
        for p in self.pieces(0):
            n = self.permanent_name(p)
            effect = None
            if n in ("Archmage Emeritus", "Archmage of Runes", "Niv-Mizzet, Parun"):
                effect = lambda n=n: self.draw(n)
            elif n == "Storm-Kiln Artist":
                effect = self.put_treasure
            elif n == "Double Vision" and previous == 0:
                effect = lambda: self.copy_fixture_spell(key, plan)
            elif n == "Thousand-Year Storm" and previous:
                def effect(previous=previous):
                    self.copy_fixture_spell(key, plan, count=previous)
            elif n == "Alania, Divergent Storm" and first_of_type:
                def effect():
                    opponents = [i for i in self.live() if i != 0]
                    if opponents:
                        chosen = min(opponents, key=self.threat)
                        self.players[chosen].stock += 1
                        self.note("opponent_draw", player=chosen, reason="Alania")
                        self.copy_fixture_spell(key, plan)
            elif n == "Jori En, Ruin Diver" and previous == 1:
                effect = lambda n=n: self.draw(n)
            elif n == "Adeliz, the Cinder Wind":
                effect = lambda: self.pump_wizards()
            elif n == "Balmor, Battlemage Captain":
                effect = lambda: self.pump_team(1, 0, trample=True)
            elif n == "Gandalf, Goblins' Bane":
                def effect(p=p):
                    if self.owner(p) == 0:
                        p.power += 1
                        p.tough += 1
                    for i in self.live():
                        if i:
                            self.players[i].life -= 1
                    self.check()
            elif n == "Veyran, Voice of Duality":
                def effect(p=p):
                    if self.owner(p) == 0:
                        p.power += 1
                        p.tough += 1
            elif n == "Jeskai Ascendancy":
                effect = lambda: self.pump_team(1, 1, untap=True)
            elif n == "Vraska, Soul of Stone":
                effect = self.put_sculpture
            elif n == "Vivi Ornitier":
                def effect(p=p):
                    if self.owner(p) == 0:
                        p.power += 1
                        p.tough += 1
                    for i in self.live():
                        if i:
                            self.players[i].life -= 1
                    self.check()
            if effect is not None:
                for _ in range(self.trigger_copies(p, cast_event=True)):
                    self.pending_gandalf.append(Pending(n, effect))

    def copy_fixture_spell(self, key, plan, count=1):
        # All copies are created during the resolving ability. Their
        # magecraft triggers go above all the copies after it finishes.
        for _ in range(count):
            self.note("copy_spell", card=key)
            self.pending_gandalf.append(Pending(key + " copy",
                lambda: self.resolve_fixture_spell(key, plan, copy=True), kind="spell", copyable=False))
        for _ in range(count):
            for p in self.pieces(0):
                n = self.permanent_name(p)
                effect = None
                if n == "Archmage Emeritus":
                    effect = lambda: self.draw("Archmage Emeritus")
                elif n == "Storm-Kiln Artist":
                    effect = self.put_treasure
                elif n == "Veyran, Voice of Duality":
                    def effect(p=p):
                        if self.owner(p) == 0:
                            p.power += 1
                            p.tough += 1
                if effect is not None:
                    for _ in range(self.trigger_copies(p, copied=True)):
                        self.pending_gandalf.append(Pending(n, effect))

    def pump_team(self, power, tough, *, trample=False, untap=False):
        for p in self.units(0):
            p.power += power
            p.tough += tough
            if trample:
                p.traits = tuple(set(p.traits) | {"trample"})
            if untap:
                p.tapped = False

    def pump_wizards(self):
        for p in self.units(0):
            if self.has_type(p, "Wizard"):
                p.power += 1
                p.tough += 1

    def put_sculpture(self):
        p = self.put_treasure()
        p.kind, p.power, p.tough = "unit", 1, 1
        p.base_power, p.base_tough = 1, 1
        p.card_types = {"artifact", "creature"}
        self.labels[p.uid] = "@Sculpture"
        return p

    def resolve_fixture_spell(self, key, plan, *, copy=False):
        # Resolve a small real effect through the Lab draw operation.
        if key in ("Big Score", "Unexpected Windfall"):
            for _ in range(2):
                self.draw(key)
            for _ in range(2):
                self.put_treasure()
        elif key == "Frantic Search":
            for _ in range(2):
                self.draw(key)
            for _ in range(min(2, len(self.hand))):
                self.graveyard.append(self.hand.pop(0))
        elif key == "Stock Up":
            top = [self.fixture_library.pop() for _ in range(min(5, len(self.fixture_library)))]
            selected = sorted(top, key=lambda k: (self.data[k]["cmc"], k), reverse=True)[:2]
            self.hand.extend(selected)
            self.fixture_library[0:0] = [k for k in top if k not in selected]
        elif key == "Flame of Anor":
            for mode, target in zip(plan.modes, plan.targets):
                if mode == "draw":
                    for _ in range(2):
                        self.draw(key)
                elif mode == "artifact" and self.owner(target) is not None:
                    self.remove(target, "destroy", key, 0)
                elif mode == "damage" and self.owner(target) is not None:
                    target.damage += 5
                    if target.damage >= target.tough:
                        self.remove(target, "destroy", key, 0)
        elif key in ("Distant Melody", "Harmonized Crescendo"):
            types = ["Wizard"]
            for _ in range(sum(any(self.has_type(p, t) for t in types) for p in self.pieces(0))):
                self.draw(key)
        elif key in ("Path to Exile", "Swords to Plowshares"):
            target = plan.targets[0]
            if self.owner(target) is not None and self.legal(target, "exile", 0):
                owner, power = self.owner(target), target.power
                self.remove(target, "exile", key, 0)
                if key == "Swords to Plowshares":
                    self.players[owner].life += max(0, power)
                # Opponent land searches are abstract in the Lab model.
                elif owner:
                    self.players[owner].lands += 1
        elif key == "Blasphemous Act":
            for p in list(self.units()):
                p.damage += 13
            self.remove_many([(p, "destroy", key, 0) for p in self.units()
                              if p.damage >= p.tough])
        elif key == "Sea Gate Restoration":
            for _ in range(len(self.hand) + 1):
                self.draw(key)
            self.no_max_hand = True
        elif key == "Valakut Awakening":
            # Conservative pilot keeps the current hand.
            self.draw(key)
        elif key == "Urza's Ruinous Blast":
            self.remove_many([(p, "exile", key, 0) for p in self.pieces()
                              if p.kind != "land" and "Legendary" not in
                              self.permanent_data(p).get("type_line", "").split()])
        elif key == "Jeskai Revelation":
            for target in plan.targets:
                if self.owner(target) is not None:
                    self.remove(target, "bounce", key, 0)
            opponents = [i for i in self.live() if i != 0]
            if opponents:
                self.players[min(opponents, key=lambda i: self.players[i].life)].life -= 4
            for _ in range(2):
                self.add(0, "unit", 1, 1, token=True)
                self.draw(key)
            self.players[0].life += 4
            self.check()
        if not copy:
            self.graveyard.append(key)

    def remove(self, x, mode, cause, actor):
        return Table.remove(self, x, mode, cause, actor)

    def put_treasure(self):
        p = self.add(0, "mana_rock", token=True)
        self.labels[p.uid] = "@Treasure"
        return p

    def draw(self, source):
        if not getattr(self, "fixture_library", []):
            raise RuntimeError("Fixture library exhausted")
        key = self.fixture_library.pop()
        self.hand.append(key)
        self.note("access", card=key, source=source)

    def before_combat(self, active):
        self.queue_gandalf_combat(active)
        self.resolve_gandalf_triggers()
