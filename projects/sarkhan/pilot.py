"""Sarkhan pilot on the existing Lab B3 table. Card actions are explicit."""
import json
from collections import Counter
from pathlib import Path
from projects.gandalf.diagnostic import DiagnosticTable
from projects.gandalf.mana import Source, casting_cost, payment_plan
from .audit import HERE
from .rules import COMMANDER
from .game_rules import SarkhanEvents
from .cost_rules import reduction
from . import mana
from .token_rules import token_plan


class SarkhanPilot(SarkhanEvents, DiagnosticTable):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data = json.loads((HERE / "oracle.json").read_text())
        self.init_sarkhan_events()
        self.graveyard, self.exile = [], []
        self.command = True
        self.command_casts = 0
        self.mana_pool = []
        self.extra_combats = 0
        self.land_dropped = False
        self.pending_end = []
        self.exiled_play = {}
        self.chosen = {}
        self.combat_hits = {}
        self.draw_count = 0
        self.no_max_hand = False

    def load_deck(self, main):
        if len(main) != 99:
            raise ValueError("Expected 99 cards")
        self.library = list(main)
        self.r.shuffle(self.library)
        self.hand = []
        self.mulls = 0
        while True:
            h = self.library[-7:]
            lands = sum(self.land_option(n) for n in h)
            if 2 <= lands <= 4 or self.mulls >= 4:
                break
            self.mulls += 1
            self.r.shuffle(self.library)
        del self.library[-7:]
        self.hand = h
        for _ in range(max(0, self.mulls - 1)):
            n = max(self.hand, key=lambda k: (not self.land_option(k), self.data[k]["cmc"]))
            self.hand.remove(n)
            self.library.insert(0, n)
        for n in self.hand:
            self.note("access", card=n, source="opening", source_kind="natural")

    def land_option(self, n):
        return n in mana.MODAL or "Land" in self.data[n]["type_line"].split(" // ")[0].split()

    def put(self, name, **kwargs):
        p = super().put(name, **kwargs)
        line = self.data[name]["type_line"].split(" — ")
        p.subtypes = frozenset(line[1].split()) if len(line) > 1 else frozenset()
        return p

    def draw(self, source):
        if not self.library:
            self.players[0].alive = False
            self.note("eliminated", player=0, cause="empty_library")
            self.check()
            return
        n = self.library.pop()
        self.hand.append(n)
        self.note("access", card=n, source=source, source_kind="natural")

    def names(self):
        return [self.dragon_name(p) for p in self.pieces(0)]

    def sources(self):
        result = []
        lands = [p for p in self.pieces(0) if p.kind == "land"]
        land_names = [self.labels[p.uid] for p in lands]
        for p in self.pieces(0):
            if p.tapped:
                continue
            n = self.labels.get(p.uid, "")
            if p.kind == "land":
                result.extend(mana.restricted_sources(n, p.uid, chosen=getattr(p, "chosen_type", "Dragon") or "Dragon"))
                colors = mana.land_colors(n, [v for v in land_names if v != n])
                if n not in ("Cavern of Souls", "Haven of the Spirit Dragon", "Maelstrom of the Spirit Dragon"):
                    if colors:
                        result.append(Source(p.uid, tuple(colors), life=int(n in ("Shivan Reef", "Fiery Islet"))))
            elif n == "@Treasure":
                result.append(Source(p.uid, tuple("UR")))
            elif n == "Sol Ring":
                result.append(Source(p.uid, ("CC",)))
            elif n in ("Arcane Signet", "Fellwar Stone"):
                result.append(Source(p.uid, tuple("UR")))
            elif n == "Talisman of Creativity":
                result.append(Source(p.uid, ("C",)))
                result.append(Source(p.uid, tuple("UR"), life=1))
            elif n == "Carnelian Orb of Dragonkind":
                result.extend(mana.restricted_sources(n, p.uid))
        return result

    def cost_reduction(self, n):
        d = self.data[n]
        return reduction(n, d["type_line"].split(" // ")[0], d.get("colors", []), self.names(),
                         creature_count=len(self.units()),
                         chosen_types={"Herald's Horn": "Dragon", "Urza's Incubator": "Dragon"})

    def payment(self, n, tax=0, x=0):
        d = self.data[n]
        symbols, _ = casting_cost(d.get("mana_cost", d.get("card_faces", [{}])[0].get("mana_cost", "")), tax=tax, x=x,
                                  reduction=self.cost_reduction(n))
        typ = d["type_line"].split(" — ")[0].split()
        filters = []
        dragons = sum(self.is_dragon(p) for p in self.pieces(0))
        for p in self.pieces(0):
            if p.tapped:
                continue
            name = self.labels.get(p.uid)
            if name == "Izzet Signet":
                filters.append((p.uid, ("1",), ("UR",)))
            elif name == "Cascade Bluffs":
                filters.append((p.uid, ("U",), ("UU", "UR", "RR")))
                filters.append((p.uid, ("R",), ("UU", "UR", "RR")))
            elif name == "Three Tree City" and dragons:
                filters.append((p.uid, ("2",), ("U"*dragons, "R"*dragons)))
        return mana.filtered_payment(symbols, self.sources(), self.mana_pool, filters,
                                     legendary="Legendary" in typ, creature="Creature" in typ,
                                     noncreature="Creature" not in typ,
                                     subtype="Dragon" if "Dragon" in d["type_line"].split() else "")


    def pay_card(self, n, tax=0, x=0):
        plan = self.payment(n, tax, x)
        if plan is None:
            return False
        used, remaining = plan
        pieces = {p.uid: p for p in self.pieces(0)}
        self.uncounterable_cast = any(self.labels.get(source.key) == "Cavern of Souls" and source.restriction.startswith("creature:") for source, _ in used)
        self.haste_cast = any(self.labels.get(source.key) in ("Carnelian Orb of Dragonkind", "Arena of Glory") for source, _ in used)
        for source, output in used:
            p = pieces[source.key]
            if self.labels.get(p.uid) == "@Treasure":
                self.remove(p, "sacrifice", "mana", 0)
            else:
                p.tapped = True
            self.players[0].life -= source.life
        self.mana_pool = list(remaining)
        return True

    def make_treasure(self):
        visitors = self.names().count("Draconic Visitor")
        kind, count = token_plan("Treasure", 1, visitor_count=visitors)
        if kind == "Treasure":
            p = self.add(0, "mana_rock", token=True)
            self.labels[p.uid] = "@Treasure"
        else:
            self.dragon_token(5, 5)
        return count

    def dragon_token(self, power, tough):
        p = self.add(0, "unit", power, tough, ("flying",), token=True)
        self.labels[p.uid] = "@Dragon"
        p.subtypes = frozenset({"Dragon"})
        self.dragon_entered(p)
        return p

    def dragon_damage(self, source, amount):
        foes = [i for i in self.live() if i]
        if not foes or amount <= 0:
            return
        target = max(foes, key=lambda i: (self.players[i].life <= amount, self.danger(i)))
        self.deal(source, target, amount)

    def deal(self, source, target, amount):
        if "Twinflame Tyrant" in self.names():
            amount *= 2 ** self.names().count("Twinflame Tyrant")
        self.players[target].life -= amount
        self.note("ability_damage", source=source.uid, player=target, amount=amount)
        self.check()

    def resolve_entry(self, p, name):
        self.dragon_entered(p)
        if "Dragon Tempest" in self.names() and "flying" in p.traits:
            p.traits = tuple(set(p.traits) | {"haste"})
        if name == "Terror of Mount Velus":
            for q in self.units(0):
                q.traits = tuple(set(q.traits) | {"double"})
        if name == "Sarkhan, Dragon Ascendant":
            if any(self.is_dragon(q) for q in self.pieces(0)) or any("Dragon" in self.data[n]["type_line"].split() for n in self.hand):
                self.make_treasure()
        if name == "Dragonhawk, Fate's Tempest":
            self.dragonhawk_trigger(p)
        if name == "Astral Dragon":
            targets = [q for q in self.pieces(0) if q.uid != p.uid and q.kind != "unit" and q.kind != "land"]
            if targets:
                target = max(targets, key=lambda q: self.data.get(self.labels.get(q.uid), {}).get("cmc", 0))
                for _ in range(2):
                    q = self.add(0, "unit", 3, 3, ("flying",), token=True)
                    self.labels[q.uid] = "@Astral copy"
                    q.subtypes = frozenset({"Dragon"})
                    self.dragon_entered(q)
        self.resolve_dragon_events()

    def dragonhawk_trigger(self, source):
        count = sum(p.power >= 4 for p in self.units(0))
        exiled = []
        for _ in range(min(count, len(self.library))):
            n = self.library.pop()
            self.exile.append(n)
            self.exiled_play[n] = self.players[0].turns + 1
            exiled.append(n)
        self.pending_end.append(("Dragonhawk", source, exiled))

    def after_damage_step(self, active, hits, step, snapshot):
        if active != 0:
            return
        for source, target, amount in hits:
            if amount <= 0:
                continue
            name = self.dragon_name(source)
            if name == "Ancient Copper Dragon":
                for _ in range(self.r.randint(1, 20)):
                    self.make_treasure()
            elif name == "Ancient Silver Dragon":
                for _ in range(self.r.randint(1, 20)):
                    self.draw(name)
                self.no_max_hand = True
            elif name == "Goldlust Triad":
                self.make_treasure()
            elif name == "Hellkite Tyrant":
                for p in list(self.pieces(target)):
                    if "artifact" in p.card_types:
                        self.players[target].board.remove(p)
                        self.players[0].board.append(p)
            elif name == "Iymrith, Desert Doom":
                self.draw(name)
                while len(self.hand) < 3:
                    self.draw(name)
            elif name == "Cavern-Hoard Dragon":
                for _ in range(sum("artifact" in p.card_types for p in self.pieces(target))):
                    self.make_treasure()
            for n in list(self.names()):
                if n == "Frostcliff Siege" or n == "Kindred Discovery" and self.is_dragon(source):
                    self.draw(n)
            if self.is_dragon(source) and "Parapet Thrasher" in self.names():
                used = getattr(self, "parapet_used", set())
                mode = next((m for m in ("exile", "damage", "artifact") if m not in used), None)
                self.parapet_used = used
                if mode:
                    used.add(mode)
                    if mode == "exile" and self.library:
                        n = self.library.pop()
                        self.exile.append(n)
                        self.exiled_play[n] = self.players[0].turns
                    elif mode == "damage":
                        for foe in self.live():
                            if foe and foe != target:
                                self.deal(source, foe, 4)
                    elif mode == "artifact":
                        artifacts = [p for p in self.pieces(target) if "artifact" in p.card_types]
                        if artifacts:
                            self.remove(max(artifacts, key=self.value), "destroy", "Parapet", 0)
        self.resolve_dragon_events()

    def token_copy(self, original, *, haste=False):
        name = self.labels.get(original.uid)
        if name not in self.data:
            return None
        p = self.put(name, token=True, chosen_type=getattr(original, "chosen_type", None))
        if haste:
            p.traits = tuple(set(p.traits) | {"haste"})
        self.permanent_effects(p, name)
        return p

    def cast_copies(self, n):
        typ = self.data[n]["type_line"].replace("—", " ").split()
        if "Creature" not in typ or "Dragon" not in typ:
            return
        count = self.names().count("Reflections of Littjara")
        for _ in range(count):
            p = self.put(n, token=True, chosen_type="Dragon")
            self.note("copy_spell", card=n)
            self.permanent_effects(p, n)

    def magda_tutor(self):
        magdas = [p for p in self.pieces(0) if self.dragon_name(p) == "Magda, Brazen Outlaw"]
        treasures = [p for p in self.pieces(0) if self.labels.get(p.uid) == "@Treasure"]
        options = [n for n in self.library if {"Artifact", "Dragon"} & set(self.data[n]["type_line"].replace("—", " ").split())
                   and not "Land" in self.data[n]["type_line"].split()]
        if not magdas or len(treasures) < 5 or not options:
            return False
        n = max(options, key=lambda k: (k in ("Terror of the Peaks", "Twinflame Tyrant", "Utvara Hellkite"),
                                        self.data[k]["cmc"]))
        for p in treasures[:5]:
            self.remove(p, "sacrifice", "Magda", 0)
        self.library.remove(n)
        self.r.shuffle(self.library)
        self.note("tutor_board", card=n, tutor="Magda, Brazen Outlaw", cost=5)
        p = self.put(n, chosen_type="Dragon")
        self.permanent_effects(p, n)
        return True

    def upkeep_cards(self):
        for p in list(self.pieces(0)):
            if self.owner(p) != 0:
                continue
            n = self.dragon_name(p)
            if n == "Bonehoard Dracosaur":
                cards = []
                for _ in range(min(2, len(self.library))):
                    k = self.library.pop()
                    self.exile.append(k)
                    self.exiled_play[k] = self.players[0].turns
                    cards.append(k)
                if any("Land" in self.data[k]["type_line"].split(" // ")[0] for k in cards):
                    q = self.add(0, "unit", 3, 1, token=True)
                    self.labels[q.uid] = "@Dinosaur"
                    q.subtypes = frozenset({"Dinosaur"})
                if any("Land" not in self.data[k]["type_line"].split(" // ")[0] for k in cards):
                    self.make_treasure()
            elif n == "Kindred Discovery":
                pass  # Triggered on entry or attack, not upkeep.
        self.resolve_dragon_events()

    def permanent_effects(self, p, name):
        if p.kind == "unit":
            self.resolve_entry(p, name)
            if self.is_dragon(p):
                for _ in range(self.names().count("Kindred Discovery")):
                    self.draw("Kindred Discovery")
                if not p.token:
                    for _ in range(self.names().count("Molten Echoes")):
                        self.token_copy(p, haste=True)
        if name == "Dragon Tempest":
            pass
        if name == "The Fire Crystal":
            for q in self.units(0):
                q.traits = tuple(set(q.traits) | {"haste"})
        if name == "Frostcliff Siege":
            p.siege_mode = "Temur"
            for q in self.units(0):
                q.power += 1
                q.traits = tuple(set(q.traits) | {"haste", "trample"})
        if name == "Shadowspear":
            candidates = self.units(0)
            if candidates:
                target = max(candidates, key=lambda q: q.power)
                if self.pay_generic(2):
                    p.kind = "gear"
                    p.power, p.traits = 1, ("trample", "lifelink")
                    self.equip(0, p, target)

    def pay_generic(self, amount):
        plan = payment_plan((str(amount),) if amount else (), self.sources(), self.mana_pool)
        if plan is None:
            return False
        used, remaining = plan
        pieces = {p.uid: p for p in self.pieces(0)}
        for source, _ in used:
            p = pieces[source.key]
            if self.labels.get(p.uid) == "@Treasure":
                self.remove(p, "sacrifice", "mana", 0)
            else:
                p.tapped = True
            self.players[0].life -= source.life
        self.mana_pool = list(remaining)
        return True

    def play_land(self, n, fetched=False):
        face = n
        lands = [self.labels[p.uid] for p in self.pieces(0) if p.kind == "land"]
        if n in mana.FETCH:
            targets = mana.fetch_targets(n, self.library)
            if not targets or self.players[0].life <= 1:
                return False
            target = max(targets, key=lambda k: len(set(mana.land_colors(k, lands)) - set().union(*(set(mana.land_colors(v, [])) for v in lands))))
            self.players[0].life -= 1
            self.library.remove(target)
            self.r.shuffle(self.library)
            self.note("access", card=target, source="fetch", source_kind="fetch")
            self.note("land", card=n)
            return self.play_land(target, fetched=True)
        tapped, life = mana.enters_tapped(n, lands, opponents=len(self.live())-1,
            opponent_lands=sum(self.players[i].lands for i in self.live() if i), pay_life=self.players[0].life > 15)
        p = self.put(n)
        p.kind, p.tapped = "land", tapped
        p.chosen_type = "Dragon"
        self.players[0].lands += 1
        self.players[0].life -= life
        self.note("land", card=n, fetched=fetched)
        return True

    def cast_card(self, n, command=False, x=0):
        if command:
            if n != COMMANDER or not self.command:
                return False
        elif n not in self.hand and n not in self.exiled_play:
            return False
        if not self.pay_card(n, 2*self.command_casts if command else 0, x):
            return False
        if command:
            self.command = False
            self.command_casts += 1
        elif n in self.hand:
            self.hand.remove(n)
        else:
            del self.exiled_play[n]
            if n in self.exile:
                self.exile.remove(n)
        self.note("cast", card=n, source_kind="command" if command else "spell")
        d = self.data[n]
        self.cast_copies(n)
        for _ in range(self.names().count("Kozilek's Unsealing")):
            if "Creature" in d["type_line"].split():
                if 4 <= d["cmc"] <= 6:
                    self.add(0, "unit", 0, 1, token=True)
                    self.add(0, "unit", 0, 1, token=True)
                elif d["cmc"] >= 7:
                    for _ in range(3):
                        self.draw(n)
        typ = d["type_line"].split(" // ")[0].split(" — ")[0].split()
        uncounterable = getattr(self, "uncounterable_cast", False)
        if not uncounterable and self.counter_development(0, "commander" if command else "unit" if "Creature" in typ else "spell"):
            if command:
                self.command = True
            else:
                self.graveyard.append(n)
            return True
        if set(typ) & {"Instant", "Sorcery"}:
            self.resolve_spell(n, x)
            self.graveyard.append(n)
        else:
            p = self.put(n, commander=command, chosen_type="Dragon")
            self.note("permanent", card=n, id=p.uid)
            if p.kind == "unit" and getattr(self, "haste_cast", False):
                p.traits = tuple(set(p.traits) | {"haste"})
            self.permanent_effects(p, n)
        return True

    def resolve_spell(self, n, x=0):
        if n == "Blasphemous Act":
            for p in list(self.units()):
                p.damage += 13
            self.remove_many([(p, "destroy", n, 0) for p in self.units()
                              if p.damage >= p.tough and "indestructible" not in p.traits])
        elif n == "Desolation of Smaug":
            for p in list(self.units()):
                if not self.is_dragon(p):
                    p.damage += 3
            self.remove_many([(p, "destroy", n, 0) for p in self.units()
                              if p.damage >= p.tough and "indestructible" not in p.traits])
            self.mana_pool.extend("RRUU")
        elif n == "Valakut Awakening":
            put = [k for k in self.hand if not self.land_option(k) and self.data[k]["cmc"] >= 5]
            for k in put:
                self.hand.remove(k)
                self.library.insert(0, k)
            for _ in range(len(put)+1):
                self.draw(n)
        elif n == "Sea Gate Restoration":
            for _ in range(len(self.hand)+1):
                self.draw(n)
            self.no_max_hand = True
        elif n == "Jeska's Will":
            foes = [i for i in self.live() if i]
            if foes:
                self.mana_pool.extend("R" * max(self.players[i].stock for i in foes))
            for _ in range(3):
                if self.library:
                    k = self.library.pop()
                    self.exile.append(k)
                    self.exiled_play[k] = self.players[0].turns
        elif n == "Vandalblast":
            # Abstract opponents expose artifact permanents on the Lab board.
            candidates = [p for p in self.pieces() if self.owner(p) != 0 and "artifact" in p.card_types]
            if candidates:
                self.remove(max(candidates, key=self.value), "destroy", n, 0)
        elif n == "Shatterskull Smashing":
            targets = [p for p in self.units() if self.owner(p) != 0]
            if targets:
                p = max(targets, key=self.value)
                p.damage += x*2 if x >= 6 else x
                if p.damage >= p.tough:
                    self.remove(p, "destroy", n, 0)
        elif self.resolve_target_spell(n, x):
            pass
        else:
            raise NotImplementedError("Unimplemented spell resolution: " + n)

    def before_combat(self, active):
        pass

    def after_attackers(self, active, attacks):
        if active:
            return
        for p, target in attacks:
            n = self.dragon_name(p)
            if n == "Goldspan Dragon":
                self.make_treasure()
            if self.is_dragon(p):
                for _ in range(self.names().count("Kindred Discovery")):
                    self.draw("Kindred Discovery")
            if n == "Dragonhawk, Fate's Tempest":
                self.dragonhawk_trigger(p)
            if n == "Scourge of the Throne":
                highest = max(self.players[i].life for i in self.live())
                if self.players[target].life == highest:
                    p.power += 1
                    p.tough += 1
                    if not getattr(p, "throne_attacked", False):
                        p.throne_attacked = True
                        for q, _ in attacks:
                            q.tapped = False
                        self.extra_combats += 1
            if n == "Smaug the Magnificent":
                self.dragon_damage(p, self.names().count("@Treasure"))
            for source in list(self.pieces(0)):
                if self.dragon_name(source) == "Utvara Hellkite" and self.is_dragon(p):
                    self.dragon_token(6, 6)
        self.resolve_dragon_events()

    def sync_responses(self):
        counters = {"Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                    "Stubborn Denial", "Strix Serenade", "Wash Away"}
        removal = {"Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift", "Sink into Stupor"}
        a = self.players[0].answers
        a.clear()
        a["counter"] = sum(n in counters for n in self.hand)
        a["remove"] = sum(n in removal for n in self.hand)
        a["protect"] = self.hand.count("Deflecting Swat")
        self.players[0].mana = len(self.mana_pool) + len({s.key for s in self.sources()})

    def resolve_target_spell(self, n, x=0):
        foes = [p for p in self.pieces() if self.owner(p) != 0]
        if n in ("Rapid Hybridization", "Reality Shift"):
            foes = [p for p in foes if p.kind == "unit"]
        elif n == "Resculpt":
            foes = [p for p in foes if {"artifact", "creature"} & p.card_types]
        elif n in ("Cyclonic Rift", "Sink into Stupor"):
            foes = [p for p in foes if p.kind != "land"]
        elif n == "Shatterskull Smashing":
            foes = [p for p in foes if p.kind == "unit"]
        else:
            return False
        if not foes:
            return False
        p = max(foes, key=self.value)
        if n == "Shatterskull Smashing":
            p.damage += x * (2 if x >= 6 else 1)
            if p.damage >= p.tough:
                self.remove(p, "destroy", n, 0)
        else:
            owner = self.owner(p)
            mode = "destroy" if n == "Rapid Hybridization" else "exile" if n in ("Reality Shift", "Resculpt") else "bounce"
            if self.targeted(0, p, mode):
                if n == "Rapid Hybridization":
                    self.add(owner, "unit", 3, 3, token=True)
                elif n == "Resculpt":
                    self.add(owner, "unit", 4, 4, token=True)
        return True

    def can_spend(self, i, cost):
        if i:
            return super().can_spend(i, cost)
        symbols = (str(cost),) if cost else ()
        return payment_plan(symbols, self.sources(), self.mana_pool) is not None

    def answer(self, i, kind, why):
        if i:
            return super().answer(i, kind, why)
        counters = {"Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                    "Stubborn Denial", "Strix Serenade", "Wash Away"}
        removal = {"Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift"}
        protection = {"Deflecting Swat"}
        pool = {"counter": counters, "remove": removal, "protect": protection}.get(kind, set())
        options = []
        for n in self.hand:
            if n not in pool:
                continue
            if n == "An Offer You Can't Refuse" and why in ("unit", "commander"):
                continue
            if n == "Strix Serenade" and why in ("engine", "spell", "wipe"):
                continue
            if n == "Stubborn Denial" and not any(p.power >= 4 for p in self.units(0)):
                continue
            if n == "Wash Away" and self.payment(n) is None:
                continue
            if n == "Deflecting Swat" and any(p.commander for p in self.pieces(0)):
                options.append((0, n, True))
            elif self.payment(n) is not None:
                options.append((self.data[n]["cmc"], n, False))
        if not options:
            return False
        _, n, free = min(options)
        if not free and not self.pay_card(n):
            return False
        self.hand.remove(n)
        self.graveyard.append(n)
        self.note("cast", card=n, source_kind="spell", reason="response:" + why)
        self.note("answer", player=0, kind=kind, card=n, reason=why)
        if n == "Arcane Denial":
            self.delayed_draws = getattr(self, "delayed_draws", 0) + 1
        return True

    def remove(self, p, mode, cause, actor):
        owner = self.owner(p)
        name = self.labels.get(p.uid) if owner == 0 else None
        ok = super().remove(p, mode, cause, actor)
        if ok and owner == 0 and name and not p.token and p.kind != "land":
            if p.commander:
                self.command = True
            elif mode == "bounce":
                self.hand.append(name)
            else:
                self.graveyard.append(name)
        return ok

    def own_turn(self):
        self.active = 0
        self.phase = "main"
        player = self.players[0]
        player.turns += 1
        for p in self.pieces(0):
            p.tapped = False
        self.mana_pool.clear()
        self.sync_responses()
        self.parapet_used = set()
        if "The Fire Crystal" in self.names() or "Frostcliff Siege" in self.names():
            for q in self.units(0):
                q.traits = tuple(set(q.traits) | {"haste"})
                if "Frostcliff Siege" in self.names():
                    q.traits = tuple(set(q.traits) | {"trample"})
                    q.power += 1
        self.land_dropped = False
        for _ in range(getattr(self, "delayed_draws", 0)):
            self.draw("Arcane Denial")
        self.delayed_draws = 0
        self.upkeep_cards()
        self.draw("turn")
        for n in list(self.names()):
            if n == "Smaug the Magnificent":
                self.make_treasure()
            elif n == "Hellkite Tyrant" and sum("artifact" in p.card_types for p in self.pieces(0)) >= 20:
                self.winner, self.reason = 0, "Hellkite Tyrant"
            elif n == "Herald's Horn":
                if self.library and "Dragon" in self.data[self.library[-1]]["type_line"].split():
                    k = self.library.pop()
                    self.hand.append(k)
                    self.note("tutor_draw", card=k, tutor=n)
            elif n == "Mystic Remora":
                age = getattr(self, "remora_age", 0) + 1
                self.remora_age = age
                if not self.pay_generic(age):
                    q = next(p for p in self.pieces(0) if self.dragon_name(p) == n)
                    self.remove(q, "sacrifice", "upkeep", 0)
        lands = [n for n in self.hand if self.land_option(n)]
        if lands:
            n = min(lands, key=lambda k: (k in mana.MODAL, k not in mana.FETCH, k))
            self.hand.remove(n)
            if not self.play_land(n):
                self.hand.append(n)
            else:
                self.land_dropped = True
        self.sync_responses()
        for _ in range(30):
            if self.magda_tutor():
                continue
            if not player.alive or self.winner is not None:
                break
            options = []
            for n in self.hand + ([COMMANDER] if self.command else []) + list(self.exiled_play):
                if self.land_option(n) and n not in mana.MODAL:
                    continue
                typ = self.data[n]["type_line"].split(" // ")[0].split(" — ")[0].split()
                if "Instant" in typ or "Sorcery" in typ:
                    if n in {"Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift", "Sink into Stupor", "Shatterskull Smashing"}:
                        if not any(self.owner(q) != 0 and q.kind == "unit" for q in self.pieces()):
                            continue
                    elif n not in {"Blasphemous Act", "Desolation of Smaug", "Valakut Awakening", "Sea Gate Restoration", "Jeska's Will", "Vandalblast"}:
                        continue
                    if n == "Blasphemous Act" and self.wipe_value(0) < 4:
                        continue
                tax = 2*self.command_casts if n == COMMANDER else 0
                if self.payment(n, tax) is None:
                    continue
                score = 10 if n in ("Sol Ring", "Arcane Signet", "Izzet Signet", "Talisman of Creativity", "Urza's Incubator", "Dragonlord's Servant", "Dragonspeaker Shaman") else 7 if n in ("Rhystic Study", "Kindred Discovery", "Mystic Remora") else 3 + self.data[n]["cmc"] if "Creature" in typ else 4
                options.append((score, n))
            if not options:
                break
            _, n = max(options)
            x = 0
            if n == "Shatterskull Smashing":
                x = next((v for v in range(10, 0, -1) if self.payment(n, x=v) is not None), 0)
                if not x:
                    break
            if not self.cast_card(n, command=n == COMMANDER, x=x):
                break
            self.sync_responses()
        self.sync_responses()
        if self.winner is None:
            self.phase = "combat"
            self.combat(0)
            while self.extra_combats and self.winner is None:
                self.extra_combats -= 1
                self.combat(0)
        self.mana_pool.clear()
        for effect, source, exiled in self.pending_end:
            if effect == "Dragonhawk":
                amount = 2 * sum(n in self.exile for n in exiled)
                for foe in list(self.live()):
                    if foe:
                        self.deal(source, foe, amount)
        self.pending_end.clear()
        self.cleanup_sarkhan()
        for n, expiry in list(self.exiled_play.items()):
            if expiry <= player.turns:
                del self.exiled_play[n]
        for p in self.pieces(0):
            if "Frostcliff Siege" in self.names() and p.kind == "unit":
                p.power -= 1
            p.traits = p.base_traits
            p.throne_attacked = False
            if getattr(p, "ascended", False):
                p.subtypes = frozenset({"Human", "Warrior"})
                p.ascended = False
        self.mana_pool.clear()
        while len(self.hand) > 7 and not self.no_max_hand:
            n = max(self.hand, key=lambda k: self.data[k]["cmc"])
            self.hand.remove(n)
            self.graveyard.append(n)
        self.phase = "end"
        self.check()
