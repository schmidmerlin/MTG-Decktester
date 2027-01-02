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
from . import battle as siege_combat


class SarkhanPilot(SarkhanEvents, DiagnosticTable):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data = json.loads((HERE / "oracle.json").read_text())
        back = self.data["Invasion of Tarkir"]["card_faces"][1]
        self.data[back["name"]] = dict(back, cmc=2, colors=["R"], keywords=["Flying", "Trample"])
        self.init_sarkhan_events()
        self.graveyard, self.exile = [], []
        self.command = True
        self.command_casts = 0
        self.overload_cast = False
        self.mana_pool = []
        self.dragon_mana = []
        self.extra_combats = 0
        self.land_dropped = False
        self.pending_end = []
        self.exiled_play = {}
        self.chosen = {}
        self.combat_hits = {}
        self.steel_damaged = {}
        self.myriad_tokens = []
        self.parapet_used = set()
        self.pending_sacrifice = []
        self.pump_changes = []
        self.dethrone_changes = []
        self.draw_count = 0
        self.no_max_hand = False
        self.siege_selected = []
        self.siege_committed = []
        self.spear_suppressed = []

    def note(self, event, **kw):
        if hasattr(self, "players"):
            kw.setdefault("own_turn", self.players[0].turns)
        return super().note(event, **kw)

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
        if name == "Roaming Throne" and kwargs.get("chosen_type"):
            p.subtypes |= {kwargs["chosen_type"]}
        if name == "Frostcliff Siege":
            p.siege_mode = self.choose_frostcliff_mode()
            self.note("siege_mode", card=name, mode=p.siege_mode)
        self.refresh_continuous()
        return p

    def choose_frostcliff_mode(self):
        """Choose between immediate combat pressure and repeatable cards."""
        units = self.units(0)
        ready = [p for p in units if self.ready(p) and p.power > 0]
        new = [p for p in units if not self.ready(p) and p.power > 0
               and p.entered == self.players[0].turns and not p.tapped]
        def connects(p):
            return any(not any(not b.tapped and self.can_block(p, b)
                               for b in self.units(i)) for i in self.live() if i)
        likely_hits = sum(connects(p) for p in ready)
        if new or (len(ready) >= 3 and likely_hits == 0):
            return "Temur"
        if likely_hits and len(self.hand) <= 4:
            return "Jeskai"
        return "Temur"

    def refresh_continuous(self):
        names = self.names()
        siege = sum(self.dragon_name(p) == "Frostcliff Siege"
                    and getattr(p, "siege_mode", "Temur") == "Temur" for p in self.pieces(0))
        haste = bool(siege or "The Fire Crystal" in names)
        for p in self.units(0):
            previous = getattr(p, "siege_bonus", 0)
            p.power += siege - previous
            p.siege_bonus = siege
            old = set(getattr(p, "continuous_traits", ()))
            traits = set(p.traits) - old
            wanted = ({"haste"} if haste else set()) | ({"trample"} if siege else set())
            added = wanted - traits
            p.traits = tuple(traits | wanted)
            p.continuous_traits = added

    def gain_life(self, amount, source):
        if amount > 0:
            self.players[0].life += amount
            self.note("gain_life", amount=amount, source=source)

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
            if p.kind == "unit" and n != "@Spawn" and p.entered >= self.players[0].turns and "haste" not in p.traits:
                continue
            if p.kind == "land":
                result.extend(mana.restricted_sources(n, p.uid, chosen=getattr(p, "chosen_type", "Dragon") or "Dragon"))
                colors = getattr(p, "land_side", None) or mana.land_colors(n, [v for v in land_names if v != n])
                if n not in ("Cavern of Souls", "Haven of the Spirit Dragon", "Maelstrom of the Spirit Dragon"):
                    if colors:
                        result.append(Source(p.uid, tuple(colors), life=int(n in ("Shivan Reef", "Fiery Islet"))))
            elif n == "@Spawn":
                result.append(Source(p.uid, ("C",)))
            elif n == "@Treasure":
                outputs = ("UU", "RR") if "Goldspan Dragon" in self.names() else ("U", "R")
                result.append(Source(p.uid, outputs))
            elif n == "Sol Ring":
                result.append(Source(p.uid, ("CC",)))
            elif n == "Arcane Signet":
                result.append(Source(p.uid, tuple("UR")))
            elif n == "Fellwar Stone":
                colors = set().union(*(set(getattr(self.players[i], "profile_colors", "")) for i in self.live() if i)) & set("UR")
                if colors:
                    result.append(Source(p.uid, tuple(sorted(colors))))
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
                         opponent_artifacts=[sum("artifact" in p.card_types for p in self.pieces(i))
                                             for i in self.live() if i],
                         chosen_types={"Herald's Horn": "Dragon", "Urza's Incubator": "Dragon"})

    def payment(self, n, tax=0, x=0, alternate=None):
        d = self.data[n]
        symbols, _ = casting_cost(alternate or d.get("card_faces", [d])[0].get("mana_cost", ""), tax=tax, x=x,
                                  reduction=self.cost_reduction(n))
        typ = d["type_line"].split(" — ")[0].split()
        filters = []
        dragons = sum(self.is_dragon(p) for p in self.pieces(0))
        for p in self.pieces(0):
            if p.tapped:
                continue
            name = self.labels.get(p.uid)
            if name == "Arena of Glory" and not getattr(p, "exerted", False):
                filters.append((p.uid, ("R",), ("RR",)))
            elif name == "Izzet Signet":
                filters.append((p.uid, ("1",), ("UR",)))
            elif name == "Cascade Bluffs":
                filters.append((p.uid, ("U",), ("UU", "UR", "RR")))
                filters.append((p.uid, ("R",), ("UU", "UR", "RR")))
            elif name == "Three Tree City" and dragons:
                filters.append((p.uid, ("2",), ("U"*dragons, "R"*dragons)))
        pool = list(self.mana_pool)
        if "Dragon" in d["type_line"].split() and "Creature" in typ:
            pool = list(self.dragon_mana) + pool
        return mana.filtered_payment(symbols, self.sources(), pool, filters,
                                     legendary="Legendary" in typ, creature="Creature" in typ,
                                     noncreature="Creature" not in typ,
                                     subtype="Dragon" if "Dragon" in d["type_line"].split() else "")


    def pay_card(self, n, tax=0, x=0, alternate=None):
        plan = self.payment(n, tax, x, alternate=alternate)
        if plan is None:
            return False
        used, remaining = plan
        pieces = {p.uid: p for p in self.pieces(0)}
        self.uncounterable_cast = any(self.labels.get(source.key) == "Cavern of Souls" and source.restriction.startswith("creature:") for source, _ in used)
        self.haste_cast = any(self.labels.get(source.key) == "Carnelian Orb of Dragonkind" or
                              self.labels.get(source.key) == "Arena of Glory" and out == "RR"
                              for source, out in used)
        for source, output in used:
            p = pieces[source.key]
            if self.labels.get(p.uid) == "Arena of Glory" and output == "RR":
                p.exerted = True
            if self.labels.get(p.uid) in ("@Treasure", "@Spawn"):
                self.remove(p, "sacrifice", "mana", 0)
            else:
                p.tapped = True
            self.players[0].life -= source.life
        if "Dragon" in self.data[n]["type_line"].split() and self.dragon_mana:
            # Keep restricted mana separate from the ordinary pool.
            available = Counter(remaining)
            general = Counter(self.mana_pool)
            for src, output in used:
                if self.labels.get(src.key) not in ("Izzet Signet", "Cascade Bluffs", "Three Tree City", "Arena of Glory"):
                    general.update(output)
            restricted = []
            for color, count in Counter(self.dragon_mana).items():
                left = min(count, max(0, available[color] - general[color]))
                restricted.extend([color] * left)
            for color in restricted:
                available[color] -= 1
            self.dragon_mana = restricted
            self.mana_pool = list(available.elements())
        else:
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
        if "Dragon Tempest" in self.names():
            p.traits = tuple(set(p.traits) | {"haste"})
        self.dragon_entered(p)
        for _ in range(self.names().count("Kindred Discovery")):
            self.draw("Kindred Discovery")
        return p

    def combat_damage_amount(self, source, target, amount):
        enemy = target in self.players[1:] or hasattr(target, "uid") and self.owner(target) not in (None, 0)
        if self.owner(source) == 0 and enemy:
            return amount * 2 ** self.names().count("Twinflame Tyrant")
        return super().combat_damage_amount(source, target, amount)

    def dragon_damage(self, source, amount):
        """Choose an opponent or a legal opposing permanent for any-target damage."""
        foes = [i for i in self.live() if i]
        if not foes or amount <= 0:
            return
        damage = amount * 2 ** self.names().count("Twinflame Tyrant")
        lethal_players = [i for i in foes if self.players[i].life <= damage]
        if lethal_players:
            self.deal(source, max(lethal_players, key=self.danger), amount)
            return
        targets = [p for p in self.pieces() if self.owner(p) != 0 and p.kind == "unit"
                   and self.legal(p, "damage", 0) and not self.protection_from(p, source)
                   and "indestructible" not in p.traits and p.shield != "indestructible"
                   and p.tough - p.damage <= damage
                   and self.value(p) + getattr(p, "priority", 0) >= 5]
        if targets:
            target = max(targets, key=lambda p: self.value(p) + getattr(p, "priority", 0))
            target.damage += damage
            self.note("ability_damage", source=source.uid, target=target.uid, amount=damage)
            if target.damage >= target.tough:
                self.remove(target, "destroy", "ability_damage", 0)
            return
        self.deal(source, max(foes, key=self.danger), amount)

    def deal(self, source, target, amount):
        if "Twinflame Tyrant" in self.names():
            amount *= 2 ** self.names().count("Twinflame Tyrant")
        self.players[target].life -= amount
        self.note("ability_damage", source=source.uid, player=target, amount=amount)
        self.check()

    def trigger_count(self, source):
        return 1 + sum(self.dragon_name(p) == "Roaming Throne" and p is not source
                       and getattr(p, "chosen_type", None) in getattr(source, "subtypes", ())
                       and source.kind == "unit" for p in self.pieces(0))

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
            for _ in range(self.trigger_count(p)):
                self.dragonhawk_trigger(p)
        if name == "Astral Dragon":
            targets = [q for q in self.pieces(0) if q.uid != p.uid and q.kind != "unit" and q.kind != "land"]
            if targets:
                target = max(targets, key=lambda q: self.data.get(self.labels.get(q.uid), {}).get("cmc", 0))
                name = self.labels.get(target.uid)
                if name in self.data:
                    for _ in range(2):
                        q = self.put(name, token=True, chosen_type=getattr(target, "chosen_type", None))
                        q.kind = "unit"
                        q.card_types.add("creature")
                        q.power = q.base_power = 3
                        q.tough = q.base_tough = 3
                        q.traits = q.base_traits = tuple(set(q.traits) | {"flying"})
                        q.subtypes = frozenset(set(getattr(q, "subtypes", ())) | {"Dragon"})
                        self.dragon_entered(q)
        self.resolve_dragon_events()

    def dragonhawk_trigger(self, source):
        count = sum(p.power >= 4 for p in self.units(0))
        exiled = []
        for _ in range(min(count, len(self.library))):
            n = self.library.pop()
            self.exile.append(n)
            self.exiled_play[n] = self.players[0].turns
            exiled.append(n)
        self.pending_end.append(("Dragonhawk", source, exiled))

    def after_damage_step(self, active, hits, step, snapshot):
        if active != 0:
            return
        jeskai = sum(self.dragon_name(p) == "Frostcliff Siege"
                     and getattr(p, "siege_mode", "Temur") == "Jeskai"
                     for p in self.pieces(0))
        if jeskai:
            damaged_players = {target for _, target, amount in hits
                               if amount > 0 and not self.damage_prevented(target)}
            for _ in range(jeskai * len(damaged_players)):
                self.draw("Frostcliff Siege")
        siege_combat.resolve_damage(self, self.siege_committed, step)
        if step == 1:
            self.siege_committed = []
        dragon_hits = {}
        # Collect all recipients in this damage step before choosing X.
        for source, target, amount in hits:
            if amount > 0 and self.dragon_name(source) == "Steel Hellkite":
                self.steel_damaged.setdefault(source.uid, set()).add(target)
        for source, target, amount in hits:
            if amount <= 0:
                continue
            name = self.dragon_name(source)
            if self.is_dragon(source):
                dragon_hits.setdefault(target, source)
            for _ in range(self.trigger_count(source)):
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
            if name == "Steel Hellkite" and not getattr(source, "hellkite_used", False):
                recipients = self.steel_damaged.get(source.uid, set())
                permanents = [p for j in recipients for p in self.pieces(j)
                              if p.kind != "land" and hasattr(p, "mana_value")]
                values = {p.mana_value for p in permanents}
                options = [v for v in values if self.payable_generic(v)]
                if options:
                    value = max(options, key=lambda v: sum(self.value(p) for p in permanents
                                                            if p.mana_value == v) - v)
                    if self.pay_generic(value):
                        source.hellkite_used = True
                        for p in permanents:
                            if p.mana_value == value:
                                self.remove(p, "destroy", name, 0)
        for source in list(self.pieces(0)):
            if self.dragon_name(source) != "Parapet Thrasher":
                continue
            for target in dragon_hits:
                for _ in range(self.trigger_count(source)):
                    mode = next((m for m in ("exile", "damage", "artifact") if m not in self.parapet_used), None)
                    if not mode:
                        break
                    self.parapet_used.add(mode)
                    if mode == "exile" and self.library:
                        n = self.library.pop()
                        self.exile.append(n)
                        self.exiled_play[n] = self.players[0].turns
                    elif mode == "damage":
                        for foe in list(self.live()):
                            if foe and foe != target:
                                self.deal(source, foe, 4)
                    elif mode == "artifact":
                        artifacts = [p for p in self.pieces(target) if "artifact" in p.card_types]
                        if artifacts:
                            self.remove(max(artifacts, key=self.value), "destroy", "Parapet", 0)
        self.resolve_dragon_events()
        if step == 1:
            for token in list(self.myriad_tokens):
                if self.owner(token) == 0:
                    self.remove(token, "exile", "myriad", 0)
            self.myriad_tokens.clear()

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
                    self.dragon_entered(q)
                if any("Land" not in self.data[k]["type_line"].split(" // ")[0] for k in cards):
                    self.make_treasure()
            elif n == "Kindred Discovery":
                pass  # Triggered on entry or attack, not upkeep.
        self.resolve_dragon_events()

    def permanent_effects(self, p, name):
        # Entering triggers still occur before the legend rule removes a duplicate.
        if name == "Invasion of Tarkir":
            p.kind = "battle"
            p.defense = 5
            p.protector = max((i for i in self.live() if i), key=self.danger, default=None)
            revealed = sum("Dragon" in self.data[n]["type_line"].split() for n in self.hand)
            self.dragon_damage(p, revealed + 2)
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
        if name in ("The Fire Crystal", "Frostcliff Siege"):
            self.refresh_continuous()
        if name == "Shadowspear":
            p.kind = "gear"
            p.power, p.tough, p.traits = 1, 1, ("trample", "lifelink")
        self.enforce_legend_rule(p, name)

    def enforce_legend_rule(self, entering, name):
        if "Legendary" not in self.data[name]["type_line"].split():
            return
        same = [p for p in self.pieces(0)
                if getattr(p, "copy_name", self.labels.get(p.uid)) == name]
        if len(same) < 2:
            return
        keep = next((p for p in same if p.commander), next((p for p in same if not p.token), same[0]))
        for p in same:
            if p is not keep and self.owner(p) == 0:
                self.remove(p, "legend", "legend_rule", 0)

    def pay_symbols(self, symbols):
        plan = payment_plan(symbols, self.sources(), self.mana_pool)
        if plan is None:
            return False
        used, remaining = plan
        pieces = {p.uid: p for p in self.pieces(0)}
        for source, _ in used:
            p = pieces[source.key]
            if self.labels.get(p.uid) in ("@Treasure", "@Spawn"):
                self.remove(p, "sacrifice", "mana", 0)
            else:
                p.tapped = True
            self.players[0].life -= source.life
        self.mana_pool = list(remaining)
        return True

    def utility_actions(self):
        """Use activated abilities after land plays and between main-phase spells."""
        if ("Cyclonic Rift" in self.hand and self.rift_board_value() >= 8
                and self.payment("Cyclonic Rift", alternate="{6}{U}") is not None):
            return
        for p in list(self.pieces(0)):
            if self.owner(p) != 0:
                continue
            n = self.dragon_name(p)
            if p.tapped:
                continue
            if n == "The Fire Crystal":
                targets = [q for q in self.units(0) if not q.token]
                if targets:
                    target = max(targets, key=lambda q: self.data.get(self.labels.get(q.uid), {}).get("cmc", 0))
                    p.tapped = True
                    if self.pay_symbols(("4", "R", "R")):
                        token = self.token_copy(target)
                        if token:
                            self.pending_sacrifice.append(token)
                    else:
                        p.tapped = False
                continue
            cost = {"Haven of the Spirit Dragon": 2,
                    "Maelstrom of the Spirit Dragon": 4}.get(n)
            if cost is None:
                continue
            dragons = [k for k in self.graveyard if k in self.data and "Dragon" in self.data[k]["type_line"].split()]
            if n == "Haven of the Spirit Dragon" and not dragons:
                continue
            if n == "Maelstrom of the Spirit Dragon" and not any(
                    "Dragon" in self.data[k]["type_line"].split() for k in self.library):
                continue
            p.tapped = True
            if not self.pay_generic(cost):
                p.tapped = False
                continue
            if n in ("Haven of the Spirit Dragon", "Maelstrom of the Spirit Dragon"):
                self.remove(p, "sacrifice", n, 0)
            if n == "Haven of the Spirit Dragon":
                k = max(dragons, key=lambda x: self.data[x]["cmc"])
                self.graveyard.remove(k)
                self.hand.append(k)
                self.note("return_hand", card=k, source=n)
            elif n == "Maelstrom of the Spirit Dragon":
                options = [k for k in self.library if "Dragon" in self.data[k]["type_line"].split()]
                k = max(options, key=lambda x: self.data[x]["cmc"])
                self.library.remove(k)
                self.r.shuffle(self.library)
                self.hand.append(k)
                self.note("tutor_draw", card=k, tutor=n)
            else:
                k = self.library.pop()
                self.exile.append(k)
                self.exiled_play[k] = self.players[0].turns + 1

    def equip_shadowspear(self):
        """Equip in the main phase after development, including useful moves."""
        if self.phase != "main":
            return False
        if ("Cyclonic Rift" in self.hand and self.rift_board_value() >= 8
                and self.payment("Cyclonic Rift", alternate="{6}{U}") is not None):
            return False
        spear = next((p for p in self.pieces(0) if self.dragon_name(p) == "Shadowspear"), None)
        units = self.units(0)
        if spear is None or not units or not self.payable_generic(2):
            return False
        old = next((p for p in units if p.uid == spear.attached_to), None)
        def score(p):
            if not self.ready(p):
                return -10
            connects = any(not any(not b.tapped and self.can_block(p, b)
                                   for b in self.units(i)) for i in self.live() if i)
            evasion = "flying" in p.traits or "menace" in p.traits
            return (p.power - int(p is old) + 4 * connects + 2 * evasion
                    + (2 if self.players[0].life <= 15 else 0))
        target = max(units, key=score)
        if target is old or (old and score(target) < score(old) + 3):
            return False
        if not self.pay_generic(2):
            return False
        spear.attached_to = target.uid
        if old:
            self.refresh_equipped(old)
        self.refresh_equipped(target)
        self.note("equip", player=0, gear=spear.uid, target=target.uid)
        return True

    def use_fiery_islet_late(self):
        """Exchange a land for a card only after development with surplus mana."""
        lands = self.pieces(0, "land")
        if len(lands) < 5 and not (len(lands) >= 4 and any(self.land_option(n) for n in self.hand)):
            return False
        if len(self.library) < 2 or ("Cyclonic Rift" in self.hand and
                self.payment("Cyclonic Rift", alternate="{6}{U}") is not None):
            return False
        p = next((p for p in lands if self.dragon_name(p) == "Fiery Islet" and not p.tapped), None)
        if p is None:
            return False
        p.tapped = True
        if not self.pay_generic(1):
            p.tapped = False
            return False
        self.remove(p, "sacrifice", "Fiery Islet", 0)
        self.draw("Fiery Islet")
        return True

    def keep_remora(self, age):
        """Evaluate cumulative upkeep before paying from untapped mana."""
        plan = payment_plan((str(age),), self.sources(), self.mana_pool)
        if plan is None:
            return False
        recent = sum(e["event"] == "opponent_spell" and e.get("kind") not in
                     {"unit", "commander", "land"} and e.get("round", -1) >= self.round - 1
                     for e in self.log)
        key_cards = {"Sol Ring", "Arcane Signet", "Izzet Signet", "Talisman of Creativity",
                     "Dragonlord's Servant", "Dragonspeaker Shaman", "Rhystic Study",
                     "Kindred Discovery", COMMANDER}
        candidates = [n for n in self.hand + ([COMMANDER] if self.command else [])
                      if n in key_cards and self.payment(n, 2*self.command_casts if n == COMMANDER else 0)
                      is not None]
        used, remaining = plan
        by_id = {p.uid: p for p in self.pieces(0)}
        tapped = [by_id[s.key] for s, _ in used]
        old_pool = self.mana_pool
        try:
            for p in tapped:
                p.tapped = True
            self.mana_pool = list(remaining)
            blocked = any(self.payment(n, 2*self.command_casts if n == COMMANDER else 0) is None
                          for n in candidates)
        finally:
            self.mana_pool = old_pool
            for p in tapped:
                p.tapped = False
        if blocked and (age >= 2 or recent == 0):
            return False
        return age <= 2 or recent >= age - 1

    def activate_cori_after_main(self):
        """Use spare mana after playing available main-phase spells."""
        if not self.library:
            return False
        for p in self.pieces(0):
            if self.labels.get(p.uid) != "Cori Mountain Monastery" or p.tapped:
                continue
            p.tapped = True
            if not self.pay_symbols(("3", "R")):
                p.tapped = False
                continue
            card = self.library.pop()
            self.exile.append(card)
            self.exiled_play[card] = self.players[0].turns + 1
            self.note("activate", card="Cori Mountain Monastery", ability="exile_top")
            return True
        return False

    def rift_targets(self, targeted=False):
        return [p for p in self.pieces() if self.owner(p) != 0 and p.kind != "land"
                and (not targeted or self.legal(p, "bounce", 0))]

    def rift_single_worthy(self, target, reason="main"):
        if target not in self.rift_targets(targeted=True):
            return False
        owner = self.owner(target)
        # A live combo payoff/attempt or a lethal attacker warrants immediate interaction.
        if reason == "combo":
            return target.kind == "part" and self.combo_ready(owner)
        if reason == "combat" and target.kind == "unit":
            lethal_damage = target.power >= self.players[0].life
            lethal_command = target.commander and (
                self.players[0].cmd_damage[target.uid] + target.power >= 21)
            if lethal_damage or lethal_command:
                return True
        value = self.value(target) + getattr(target, "priority", 0)
        return (target.kind == "stax" or value >= 9 or
                (target.kind == "unit" and target.power >= 7))

    def rift_board_value(self):
        # Mana rocks and low-impact permanents contribute little to a temporary reset.
        def impact(p):
            if p.kind == "mana_rock":
                return 1
            if p.kind == "gear":
                return 2 + max(0, p.power) * .5
            return max(1, self.value(p) + getattr(p, "priority", 0)
                       + (.35 * max(0, p.power) if p.kind == "unit" else 0))
        return sum(impact(p) for p in self.rift_targets())

    def rift_main_worthy(self):
        return any(self.rift_single_worthy(p) for p in self.rift_targets(targeted=True))

    def rift_reserve_blocks(self, card, tax=0):
        """Keep overload mana when a worthwhile reset is already available."""
        if ("Cyclonic Rift" not in self.hand or card == "Cyclonic Rift"
                or self.rift_board_value() < 8):
            return False
        sources = self.sources()
        if self.payment("Cyclonic Rift", alternate="{6}{U}") is None:
            return False
        payment = self.payment(card, tax)
        if payment is None:
            return False
        used, remaining = payment
        spent = {source.key for source, _ in used}
        return payment_plan(("6", "U"), [s for s in sources if s.key not in spent],
                            remaining) is None

    def rift_overload_window(self, active, window):
        if active == 0 or active not in self.live() or "Cyclonic Rift" not in self.hand:
            return False
        if self.payment("Cyclonic Rift", alternate="{6}{U}") is None:
            return False
        targets = self.rift_targets()
        if not targets:
            return False
        if window == "before_combat":
            # Spend the reset early only to prevent an imminent combat loss.
            attackers = [p for p in self.units(active) if not p.tapped and p.power > 0
                         and (p.entered < self.players[active].turns or "haste" in p.traits)]
            blockers = [p for p in self.units(0) if not p.tapped]
            blocks = {}
            for a in sorted(attackers, key=lambda p: -p.power):
                legal = [b for b in blockers if self.can_block(a, b)]
                if legal:
                    b = max(legal, key=lambda p: p.tough)
                    blockers.remove(b)
                    blocks[a.uid] = [b]
            worthy = self.projected_kill(0, attackers, blocks)
        elif window == "end_step":
            worthy = self.rift_board_value() >= 8
        else:
            return False
        if not worthy:
            return False
        self.note("rift_decision", mode="overload", window=window,
                  board_value=round(self.rift_board_value(), 2))
        return self.cast_card("Cyclonic Rift", overload=True)

    def combat(self, i):
        if i:
            self.rift_overload_window(i, "before_combat")
        return super().combat(i)

    def payable_generic(self, amount):
        return payment_plan((str(amount),) if amount else (), self.sources(), self.mana_pool) is not None

    def pay_generic(self, amount):
        plan = payment_plan((str(amount),) if amount else (), self.sources(), self.mana_pool)
        if plan is None:
            return False
        used, remaining = plan
        pieces = {p.uid: p for p in self.pieces(0)}
        for source, _ in used:
            p = pieces[source.key]
            if self.labels.get(p.uid) in ("@Treasure", "@Spawn"):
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
        if n == "Riverglide Pathway":
            blue_need = sum(self.data[k].get("mana_cost", "").count("{U}") for k in self.hand)
            red_need = sum(self.data[k].get("mana_cost", "").count("{R}") for k in self.hand)
            p.land_side = "R" if red_need > blue_need else "U"
        if n == "Thundering Falls" and self.library:
            top = self.library[-1]
            if self.data[top]["cmc"] >= 6 and sum(q.kind == "land" for q in self.pieces(0)) < 5:
                self.graveyard.append(self.library.pop())
                self.note("surveil", card=top, destination="graveyard")
            else:
                self.note("surveil", card=top, destination="top")
        self.players[0].lands += 1
        self.players[0].life -= life
        self.note("land", card=n, fetched=fetched)
        return True

    def cast_card(self, n, command=False, x=0, overload=False):
        if command:
            if n != COMMANDER or not self.command:
                return False
        elif n not in self.hand and n not in self.exiled_play:
            return False
        protected = False
        if self.data[n]["cmc"] >= 4:
            for land in self.pieces(0):
                if self.labels.get(land.uid) != "Mistrise Village" or land.tapped:
                    continue
                if not any(self.players[i].archetype == "control_combo" and self.players[i].mana >= 2
                           for i in self.live() if i):
                    continue
                land.tapped = True
                activation = payment_plan(("U",), self.sources(), self.mana_pool)
                possible = False
                if activation is not None:
                    used, rest = activation
                    by_id = {p.uid: p for p in self.pieces(0)}
                    for src, _ in used:
                        by_id[src.key].tapped = True
                    old_pool = self.mana_pool
                    self.mana_pool = list(rest)
                    possible = self.payment(n, 2*self.command_casts if command else 0, x) is not None
                    self.mana_pool = old_pool
                    for src, _ in used:
                        by_id[src.key].tapped = False
                if possible and self.pay_symbols(("U",)):
                    protected = True
                    self.note("uncounterable", source="Mistrise Village", card=n)
                    break
                land.tapped = False
        self.uncounterable_cast = False
        self.haste_cast = False
        if overload:
            costs = {"Cyclonic Rift": "{6}{U}", "Vandalblast": "{4}{R}"}
            if n not in costs or not self.pay_card(n, alternate=costs[n]):
                return False
        elif not self.pay_card(n, 2*self.command_casts if command else 0, x):
            return False
        self.overload_cast = overload
        if command:
            self.command = False
            self.command_casts += 1
        elif n in self.hand:
            self.hand.remove(n)
        else:
            if n in self.exile:
                self.exile.remove(n)
            if n not in self.exile:
                self.exiled_play.pop(n, None)
        self.note("cast", card=n, source_kind="command" if command else "spell")
        d = self.data[n]
        self.cast_copies(n)
        for _ in range(self.names().count("Kozilek's Unsealing")):
            if "Creature" in d["type_line"].split():
                if 4 <= d["cmc"] <= 6:
                    for _ in range(2):
                        spawn = self.add(0, "unit", 0, 1, token=True)
                        self.labels[spawn.uid] = "@Spawn"
                        spawn.subtypes = frozenset({"Eldrazi", "Spawn"})
                        self.dragon_entered(spawn)
                elif d["cmc"] >= 7:
                    for _ in range(3):
                        self.draw(n)
        typ = d["type_line"].split(" // ")[0].split(" — ")[0].split()
        uncounterable = protected or getattr(self, "uncounterable_cast", False)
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
                p.damage += 13 * (2 ** self.names().count("Twinflame Tyrant") if self.owner(p) != 0 else 1)
            self.remove_many([(p, "destroy", n, 0) for p in self.units()
                              if p.damage >= p.tough and "indestructible" not in p.traits])
        elif n == "Desolation of Smaug":
            for p in list(self.units()):
                if not self.is_dragon(p):
                    p.damage += 3 * (2 ** self.names().count("Twinflame Tyrant") if self.owner(p) != 0 else 1)
            self.remove_many([(p, "destroy", n, 0) for p in self.units()
                              if p.damage >= p.tough and "indestructible" not in p.traits])
            self.dragon_mana.extend("RRUU")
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
            has_commander = any(p.commander for p in self.pieces(0))
            use_mana = has_commander or len(self.hand) >= 4
            use_exile = has_commander or not use_mana
            if foes and use_mana:
                self.mana_pool.extend("R" * max(self.players[i].stock for i in foes))
            for _ in range(3 if use_exile else 0):
                if self.library:
                    k = self.library.pop()
                    self.exile.append(k)
                    self.exiled_play[k] = self.players[0].turns
        elif n == "Vandalblast":
            candidates = [p for p in self.pieces() if self.owner(p) != 0 and "artifact" in p.card_types]
            self.activate_shadowspear(candidates)
            candidates = [p for p in candidates if self.legal(p, "destroy", 0)]
            if candidates and not self.overload_cast:
                candidates = [max(candidates, key=self.value)]
            for p in candidates:
                self.remove(p, "destroy", n, 0)
        elif n == "Cyclonic Rift" and self.overload_cast:
            for p in list(self.pieces()):
                if self.owner(p) != 0 and p.kind != "land":
                    self.remove(p, "bounce", n, 0)
        elif n == "Shatterskull Smashing":
            targets = [p for p in self.units() if self.owner(p) != 0]
            if targets:
                targets.sort(key=self.value, reverse=True)
                budget = 2*x if x >= 6 else x
                for p in targets[:2]:
                    if budget <= 0:
                        break
                    multiplier = 2 ** self.names().count("Twinflame Tyrant")
                    amount = min(budget, max(1, (p.tough - p.damage + multiplier - 1) // multiplier))
                    p.damage += amount * multiplier
                    budget -= amount
                    if p.damage >= p.tough:
                        self.remove(p, "destroy", n, 0)
        elif self.resolve_target_spell(n, x):
            pass
        else:
            raise NotImplementedError("Unimplemented spell resolution: " + n)

    def before_combat(self, active):
        if active:
            return
        if ("Cyclonic Rift" in self.hand and self.rift_board_value() >= 8
                and self.payment("Cyclonic Rift", alternate="{6}{U}") is not None):
            return
        for p in list(self.units(0)):
            n = self.dragon_name(p)
            if n not in ("Steel Hellkite", "Scourge of Valkas"):
                continue
            cost = ("2",) if n == "Steel Hellkite" else ("R",)
            while self.pay_symbols(cost):
                p.power += 1
                self.pump_changes.append(p)


    def siege_attacks(self, attacks):
        self.siege_selected = siege_combat.select_attacks(self, attacks)
        self.siege_committed = []

    def before_blockers(self, active, attacks):
        if active == 0:
            self.siege_committed = siege_combat.divert_before_blocks(self, attacks, self.siege_selected)
            self.siege_selected = []

    def after_attackers(self, active, attacks):
        if active:
            # The abstract combat response has no target context.
            threats = [p for p, defender in attacks if defender == 0
                       and self.rift_single_worthy(p, "combat")]
            if threats and "Cyclonic Rift" in self.hand and self.payment("Cyclonic Rift") is not None:
                target = max(threats, key=self.value)
                self.response_target = target
                try:
                    if self.answer(0, "remove", "combat"):
                        card = self.last_answer
                        self.targeted(0, target, "bounce" if card in ("Cyclonic Rift", "Sink into Stupor") else
                                      "destroy" if card == "Rapid Hybridization" else "exile")
                finally:
                    self.response_target = None
            return
        declared = list(attacks)
        self.siege_attacks(attacks)
        battle_attackers = {p.uid for p, _, _ in self.siege_selected}
        for p, target in declared:
            n = self.dragon_name(p)
            for q in self.pieces(0):
                if self.dragon_name(q) == "Defiant Thundermaw" and self.is_dragon(p):
                    for _ in range(self.trigger_count(q)):
                        self.dragon_damage(q, 2)
            repeats = self.trigger_count(p)
            if n == "Goldspan Dragon":
                before = self.names().count("@Treasure")
                for _ in range(repeats):
                    self.make_treasure()
                if self.names().count("@Treasure") > before:
                    self.goldspan_combat_income = True
            if self.is_dragon(p):
                for _ in range(self.names().count("Kindred Discovery")):
                    self.draw("Kindred Discovery")
            if n == "Dragonhawk, Fate's Tempest":
                for _ in range(repeats):
                    self.dragonhawk_trigger(p)
            if n == "Goldlust Triad":
                for _ in range(repeats):
                    for foe in self.live():
                        if foe and foe != target:
                            token = self.token_copy(p)
                            if token:
                                token.tapped = True
                                attacks.append((token, foe))
                                self.myriad_tokens.append(token)
            if n == "Scourge of the Throne" and p.uid not in battle_attackers:
                highest = max(self.players[i].life for i in self.live())
                if self.players[target].life == highest:
                    for _ in range(repeats):
                        p.power += 1
                        p.tough += 1
                        self.dethrone_changes.append(p)
                    if not getattr(p, "throne_attacked", False):
                        for q, _ in attacks:
                            q.tapped = False
                        self.extra_combats += repeats
                p.throne_attacked = True
            if n == "Magda, Brazen Outlaw":
                for _ in range(repeats):
                    self.make_treasure()
            if n == "Smaug the Magnificent":
                for _ in range(repeats):
                    self.dragon_damage(p, self.names().count("@Treasure"))
            for source in list(self.pieces(0)):
                if self.dragon_name(source) == "Utvara Hellkite" and self.is_dragon(p):
                    for _ in range(self.trigger_count(source)):
                        self.dragon_token(6, 6)
        self.resolve_dragon_events()

    def sync_responses(self):
        counters = {"Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                    "Stubborn Denial", "Strix Serenade", "Wash Away"}
        removal = {"Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift", "Sink into Stupor", "Otawara, Soaring City"}
        a = self.players[0].answers
        a.clear()
        a["counter"] = sum(n in counters for n in self.hand)
        a["remove"] = sum(n in removal for n in self.hand)
        a["protect"] = self.hand.count("Deflecting Swat")
        self.players[0].mana = len(self.mana_pool) + len({s.key for s in self.sources()})

    def activate_shadowspear(self, targets):
        """Remove opposing hexproof/indestructible when it improves a removal line."""
        if "Shadowspear" not in self.names() or not any(
                {"hexproof", "indestructible"} & set(p.traits) or
                p.shield in ("hexproof", "indestructible") for p in targets):
            return False
        if not self.pay_generic(1):
            return False
        for p in self.pieces():
            if self.owner(p) == 0:
                continue
            removed = set(p.traits) & {"hexproof", "indestructible"}
            shield = p.shield if p.shield in ("hexproof", "indestructible") else ""
            if removed or shield:
                self.spear_suppressed.append((p, removed, shield))
                p.traits = tuple(t for t in p.traits if t not in removed)
                if shield:
                    p.shield = ""
        self.note("activate", card="Shadowspear", ability="remove_hexproof_indestructible")
        return True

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
            return n == "Cyclonic Rift"
        if n != "Shatterskull Smashing":
            self.activate_shadowspear(foes)
            mode = ("destroy" if n == "Rapid Hybridization" else
                    "bounce" if n in ("Cyclonic Rift", "Sink into Stupor") else "exile")
            foes = [p for p in foes if self.legal(p, mode, 0)]
            if not foes:
                return n == "Cyclonic Rift"
            if n == "Cyclonic Rift":
                worthy = [p for p in foes if self.rift_single_worthy(p)]
                if worthy:
                    foes = worthy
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

    def targeted(self, i, x, mode="exile"):
        if not self.legal(x, mode, i):
            return False
        if self.owner(x) == 0 and self.dragon_name(x) == "Goldspan Dragon":
            for _ in range(self.trigger_count(x)):
                self.make_treasure()
        if i != 0 and self.owner(x) == 0 and self.value(x) >= 5 and "Deflecting Swat" in self.hand:
            scope, _ = self.removal_spec(i)
            # The Lab may already have consumed the opponent's answer when
            # targeted() is called. In that case preserve the original target's
            # permanent type as a conservative proxy for the spell's scope.
            def legal_redirect(p):
                if p is x or not self.legal(p, mode, i):
                    return False
                if scope == "any":
                    return True
                if scope != "unavailable":
                    return scope in p.card_types
                return bool(set(p.card_types) & set(x.card_types))
            alternatives = [p for p in self.pieces() if legal_redirect(p)]
            if alternatives and self.answer(0, "protect", "targeted"):
                redirected = max(alternatives, key=lambda p: (self.owner(p) != 0, self.value(p)))
                self.note("redirect", original=x.uid, target=redirected.uid)
                self.remove(redirected, mode, "redirect", i)
                return False
        if i and self.owner(x) == 0:
            name = self.dragon_name(x)
            ward = 2 if name == "Roaming Throne" else 4 if name == "Iymrith, Desert Doom" and not x.tapped else 0
            if ward:
                if self.players[i].mana < ward:
                    self.note("ward_counter", card=name, player=i, cost=ward)
                    return False
                self.players[i].mana -= ward
            if name == "Terror of the Peaks":
                if self.players[i].life <= 3:
                    return False
                self.players[i].life -= 3
        # Avoid the Lab's abstract protection shortcut for this pilot.
        count = self.players[0].answers["protect"]
        self.players[0].answers["protect"] = 0
        try:
            return super().targeted(i, x, mode)
        finally:
            self.players[0].answers["protect"] = count

    def spend(self, i, cost, why):
        ok = super().spend(i, cost, why)
        if not ok or i == 0 or not hasattr(self, "data") or not hasattr(self, "library"):
            return ok
        cast_kinds = {"unit", "commander", "engine", "spell", "ramp", "stax", "fort",
                      "part", "gear", "draw", "wipe", "counter", "remove"}
        if why not in cast_kinds:
            return ok
        for n in list(self.names()):
            tax = 1 if n == "Rhystic Study" else 4 if n == "Mystic Remora" and why not in {"unit", "commander"} else 0
            if not tax:
                continue
            if self.players[i].mana >= tax:
                self.players[i].mana -= tax
                self.note("unless_pay", player=i, card=n, amount=tax)
            else:
                self.draw(n)
        return ok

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
        removal = {"Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift", "Sink into Stupor"}
        protection = {"Deflecting Swat"}
        pool = {"counter": counters, "remove": removal, "protect": protection}.get(kind, set())
        target = getattr(self, "response_target", None)
        if kind == "remove" and target is not None and "Otawara, Soaring City" in self.hand:
            if {"artifact", "creature", "enchantment", "planeswalker"} & target.card_types:
                legends = sum("Legendary" in self.data.get(self.labels.get(p.uid), {}).get("type_line", "").split()
                              for p in self.units(0))
                cost = (str(max(0, 3 - legends)), "U")
                if self.pay_symbols(cost):
                    self.hand.remove("Otawara, Soaring City")
                    self.graveyard.append("Otawara, Soaring City")
                    self.last_answer = "Otawara, Soaring City"
                    self.note("activate", card=self.last_answer, reason="channel")
                    return True
        options = []
        for n in self.hand:
            if n not in pool:
                continue
            if n == "Cyclonic Rift" and target is None:
                continue
            target = getattr(self, "response_target", None)
            if kind == "remove" and target is not None:
                if n in ("Rapid Hybridization", "Reality Shift") and target.kind != "unit":
                    continue
                if n == "Resculpt" and not ({"artifact", "creature"} & target.card_types):
                    continue
                if n in ("Cyclonic Rift", "Sink into Stupor") and target.kind == "land":
                    continue
                if n == "Cyclonic Rift" and not self.rift_single_worthy(target, why):
                    continue
            if n == "An Offer You Can't Refuse" and why in ("unit", "commander"):
                continue
            # The Lab represents ramp rocks, gear and combo parts as
            # artifacts, and units/commanders as creatures. Other action
            # categories do not establish a legal Strix target.
            if n == "Strix Serenade" and why not in ("unit", "commander", "ramp", "gear", "part"):
                continue
            if n == "Stubborn Denial" and (why in ("unit", "commander") or not any(p.power >= 4 for p in self.units(0))):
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
        if n == "Wash Away" and why != "commander":
            if not self.pay_symbols(("1", "U", "U")):
                return False
        elif not free and not self.pay_card(n):
            return False
        self.hand.remove(n)
        self.graveyard.append(n)
        self.last_answer = n
        self.note("cast", card=n, source_kind="spell", reason="response:" + why)
        self.note("answer", player=0, kind=kind, card=n, reason=why)
        if n == "Arcane Denial":
            self.delayed_draws = getattr(self, "delayed_draws", 0) + 1
            if self.active:
                self.players[self.active].stock += 1
        if n == "Strix Serenade" and self.active:
            self.add(self.active, "unit", 2, 2, ("flying",), token=True)
        if n == "An Offer You Can't Refuse" and self.active:
            self.players[self.active].mana += 2
            self.note("opponent_treasures", player=self.active, amount=2)
        return True

    def respond_remove(self, i, target, why):
        if i:
            return super().respond_remove(i, target, why)
        self.response_target = target
        try:
            if not self.answer(0, "remove", why):
                return False
        finally:
            self.response_target = None
        card = self.last_answer
        mode = ("destroy" if card == "Rapid Hybridization" else
                "exile" if card in ("Reality Shift", "Resculpt") else "bounce")
        owner = self.owner(target)
        if self.targeted(0, target, mode):
            if card == "Rapid Hybridization":
                self.add(owner, "unit", 3, 3, token=True)
            elif card == "Resculpt":
                self.add(owner, "unit", 4, 4, token=True)
            elif card == "Reality Shift":
                self.add(owner, "unit", 2, 2)
        return True

    def remove(self, p, mode, cause, actor):
        owner = self.owner(p)
        name = self.labels.get(p.uid) if owner == 0 else None
        ok = super().remove(p, mode, cause, actor)
        if ok and owner == 0:
            self.refresh_continuous()
            self.sarkhan_originals.pop(p.uid, None)
            if p.kind == "land":
                self.players[0].lands = max(0, self.players[0].lands - 1)
        if ok and owner == 0 and name and not p.token and p.kind != "land":
            if p.commander:
                self.command = True
            elif mode == "bounce":
                self.hand.append("Invasion of Tarkir" if name == "Defiant Thundermaw" else name)
            elif mode == "exile":
                self.exile.append("Invasion of Tarkir" if name == "Defiant Thundermaw" else name)
            else:
                self.graveyard.append("Invasion of Tarkir" if name == "Defiant Thundermaw" else name)
        return ok

    def land_priority(self, name):
        lands = [self.labels[p.uid] for p in self.pieces(0) if p.kind == "land"]
        wanted = Counter(c for n in self.hand for c in self.data[n].get("mana_cost", "") if c in "UR")
        have = set().union(*(set(mana.land_colors(n, [x for x in lands if x != n])) for n in lands))
        if name in mana.FETCH:
            targets = mana.fetch_targets(name, self.library)
            colors = set().union(*(set(mana.land_colors(t, lands)) for t in targets))
            tapped = False
        else:
            colors = set(mana.land_colors(name, lands))
            tapped, _ = mana.enters_tapped(name, lands, opponents=len(self.live())-1,
                opponent_lands=sum(self.players[i].lands for i in self.live() if i),
                pay_life=self.players[0].life > 15)
        missing = sum(wanted[c] for c in colors - have)
        return (not tapped, missing, len(colors), name not in mana.MODAL, name)

    def goldspan_setup(self):
        """An untransformed Sarkhan can copy Goldspan before attackers."""
        return (self.phase == "main" and any(i for i in self.live())
                and any(getattr(p, "commander", False) and
                        getattr(p, "copy_name", None) is None and
                        self.dragon_name(p) == COMMANDER and not p.tapped
                        for p in self.pieces(0)))

    def goldspan_postcombat(self):
        """Spend attack-generated Treasures on useful Dragons after combat."""
        if not getattr(self, "goldspan_combat_income", False) or self.winner is not None:
            return
        self.phase = "post"
        for _ in range(10):
            if self.winner is not None:
                break
            options = [n for n in self.hand + list(self.exiled_play)
                       if "Dragon" in self.data[n]["type_line"].split()
                       and "Creature" in self.data[n]["type_line"].split()
                       and self.payment(n) is not None]
            if not options:
                break
            n = max(options, key=lambda k: (self.card_priority(k), k))
            if not self.cast_card(n):
                break
            self.sync_responses()

    def card_priority(self, n):
        turn = self.players[0].turns
        if n == "Goldspan Dragon" and self.goldspan_setup():
            # Cast before other Dragons so Sarkhan can copy it and both
            # can attack. Keep urgent interaction and board resets ahead.
            return 10.5
        ramp = {"Sol Ring", "Arcane Signet", "Izzet Signet", "Talisman of Creativity", "Fellwar Stone",
                "Carnelian Orb of Dragonkind", "Urza's Incubator", "Dragonlord's Servant",
                "Dragonspeaker Shaman", "Ruby Medallion", "Herald's Horn"}
        engines = {"Rhystic Study", "Mystic Remora", "Kindred Discovery", "Kozilek's Unsealing",
                   "Reflections of Littjara", "Molten Echoes", "Dragon Tempest"}
        if n in ramp:
            return 12 if turn <= 4 else 6
        if n in engines:
            return 10 if turn <= 5 else 8
        if n == COMMANDER:
            return 11 if any("Dragon" in self.data[k]["type_line"].split() for k in self.hand) else 6
        if n == "Cyclonic Rift":
            return 9
        if n in {"Blasphemous Act", "Desolation of Smaug", "Vandalblast"}:
            return 11 if self.wipe_value(0) >= 4 else 5
        if n in {"Rapid Hybridization", "Reality Shift", "Resculpt", "Sink into Stupor", "Shatterskull Smashing"}:
            targets = [q for q in self.units() if self.owner(q) != 0]
            return 9 if targets and max(self.value(q) for q in targets) >= 7 else 2
        if n in {"Jeska's Will", "Sea Gate Restoration", "Valakut Awakening"}:
            return 8 if len(self.hand) <= 4 else 5
        if "Creature" in self.data[n]["type_line"].split():
            return 7 + self.data[n]["cmc"] / 10
        return 4

    def own_turn(self):
        self.active = 0
        self.phase = "main"
        self.goldspan_combat_income = False
        player = self.players[0]
        player.turns += 1
        for p in self.pieces(0):
            if getattr(p, "exerted", False):
                p.exerted = False
            else:
                p.tapped = False
        self.mana_pool.clear()
        self.sync_responses()
        self.parapet_used = set()
        self.steel_damaged.clear()
        self.refresh_continuous()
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
                q = next(p for p in self.pieces(0) if self.dragon_name(p) == n)
                age = getattr(q, "age_counters", 0) + 1
                q.age_counters = age
                keep = self.keep_remora(age)
                self.note("remora_upkeep", age=age, paid=keep)
                if not keep or not self.pay_generic(age):
                    self.remove(q, "sacrifice", "upkeep", 0)
        lands = [n for n in self.hand + list(self.exiled_play) if self.land_option(n)]
        if lands:
            n = max(lands, key=self.land_priority)
            zone = self.hand if n in self.hand else self.exile
            zone.remove(n)
            if not self.play_land(n):
                zone.append(n)
            else:
                self.land_dropped = True
                if zone is self.exile and n not in self.exile:
                    self.exiled_play.pop(n, None)
        self.utility_actions()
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
                    if n == "Vandalblast" and not any(self.owner(q) != 0 and "artifact" in q.card_types for q in self.pieces()):
                        continue
                    if n == "Desolation of Smaug" and not any(self.owner(q) != 0 and not self.is_dragon(q) for q in self.units()):
                        continue
                    if n == "Cyclonic Rift":
                        if not self.rift_main_worthy():
                            continue
                    elif n in {"Rapid Hybridization", "Reality Shift", "Resculpt", "Sink into Stupor", "Shatterskull Smashing"}:
                        if not any(self.owner(q) != 0 and q.kind == "unit" for q in self.pieces()):
                            continue
                    elif n in getattr(self, "extra_spells", ()):
                        if not self.extra_cast_worthy(n):
                            continue
                    elif n not in {"Blasphemous Act", "Desolation of Smaug", "Valakut Awakening", "Sea Gate Restoration", "Jeska's Will", "Vandalblast"}:
                        continue
                    if n == "Blasphemous Act" and self.wipe_value(0) < 4:
                        continue
                tax = 2*self.command_casts if n == COMMANDER else 0
                if self.payment(n, tax) is None:
                    continue
                if self.rift_reserve_blocks(n, tax):
                    continue
                score = self.card_priority(n)
                options.append((score, n))
            if not options:
                if self.activate_cori_after_main():
                    continue
                break
            _, n = max(options)
            x = 0
            if n == "Shatterskull Smashing":
                x = next((v for v in range(10, 0, -1) if self.payment(n, x=v) is not None), 0)
                if not x:
                    break
            overload = False
            if n == "Vandalblast":
                targets = [p for p in self.pieces() if self.owner(p) != 0 and "artifact" in p.card_types]
                if len(targets) >= 2 and self.payment(n, alternate="{4}{R}") is not None:
                    overload = True
            if not self.cast_card(n, command=n == COMMANDER, x=x, overload=overload):
                break
            self.utility_actions()
            self.sync_responses()
        self.sync_responses()
        if self.winner is None:
            self.equip_shadowspear()
            self.phase = "combat"
            self.combat(0)
            while self.extra_combats and self.winner is None:
                self.extra_combats -= 1
                self.combat(0)
        if self.winner is None:
            self.goldspan_postcombat()
            self.use_fiery_islet_late()
        self.mana_pool.clear()
        self.dragon_mana.clear()
        for effect, source, exiled in self.pending_end:
            if effect == "Dragonhawk":
                amount = 2 * sum(n in self.exile for n in exiled)
                for foe in list(self.live()):
                    if foe:
                        self.deal(source, foe, amount)
        self.pending_end.clear()
        for p in self.pending_sacrifice:
            if self.owner(p) == 0:
                self.remove(p, "sacrifice", "The Fire Crystal", 0)
        self.pending_sacrifice.clear()
        for p in self.dethrone_changes:
            if self.owner(p) == 0:
                p.power += 0  # +1/+1 counters remain on the permanent.
        self.dethrone_changes.clear()
        for p in self.pump_changes:
            if self.owner(p) == 0:
                p.power -= 1
        self.pump_changes.clear()
        self.cleanup_sarkhan()
        self.steel_damaged.clear()
        for p, removed, shield in self.spear_suppressed:
            if self.owner(p) is not None:
                p.traits = tuple(set(p.traits) | removed)
                if shield and not p.shield:
                    p.shield = shield
        self.spear_suppressed.clear()
        for n, expiry in list(self.exiled_play.items()):
            if expiry <= player.turns:
                del self.exiled_play[n]
        for p in self.pieces(0):
            p.traits = p.base_traits
            p.continuous_traits = ()
            p.throne_attacked = False
            p.hellkite_used = False
            if getattr(p, "ascended", False):
                p.subtypes = frozenset({"Human", "Druid"})
                p.ascended = False
        self.mana_pool.clear()
        while len(self.hand) > 7 and not self.no_max_hand:
            n = max(self.hand, key=lambda k: self.data[k]["cmc"])
            self.hand.remove(n)
            self.graveyard.append(n)
        self.refresh_continuous()
        self.phase = "end"
        self.check()


def game(seed, seat=0, *, pilot_class=None, deck=None):
    """Run one game on the unchanged B3 opponents with rotated turn order."""
    from projects.gandalf.diagnostic import b3
    import schedule
    if pilot_class is None:
        from .testboard_pilot import TestboardPilot
        pilot_class = TestboardPilot
    names = [line.split(" ", 1)[1] for line in (HERE / "baseline.txt").read_text().splitlines()
             if line.strip() for _ in range(int(line.split(" ", 1)[0]))]
    profiles = schedule.pod_for_game(seed, 0, "balanced")[1:]
    cfg = b3.calibrated()
    table = pilot_class(["pilot", *profiles], seed=seed, config=cfg)
    table.load_deck(names[:-1] if deck is None else deck)
    for rnd in range(1, cfg.limit + 1):
        table.round = rnd
        for i in [(j - seat) % 4 for j in range(4)]:
            if i not in table.live():
                continue
            if i == 0:
                table.own_turn()
            else:
                table.phase = "main"
                table.start(i)
                if hasattr(table, "after_opponent_start"):
                    table.after_opponent_start(i)
                table.develop(i)
                table.check()
                if table.winner is None:
                    table.combat(i)
                if table.postcombat and table.winner is None and i in table.live():
                    table.phase = "post"
                    table.develop(i)
                if table.winner is None and i in table.live():
                    table.phase = "end"
                    table.rift_overload_window(i, "end_step")
                    table.mana_pool.clear()
            table.check()
            table.finish()
            if table.winner is not None:
                break
        if table.winner is not None:
            break
    outcome = {None: "limit", -1: "draw", 0: "win"}.get(table.winner, "loss")
    return dict(seed=seed, seat=seat, outcome=outcome, round=table.round,
                winner=table.winner, reason=table.reason, events=table.log)
