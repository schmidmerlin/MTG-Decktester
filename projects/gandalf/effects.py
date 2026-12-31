"""Card actions and continuous effects for the Gandalf pilot."""
from .rules import GANDALF, Pending, spell_type, spell_face
from .spell_policy import Plan, COUNTERS, REMOVAL
from .mana import cost_symbols


class GandalfEffects:
    def initialize_effects(self):
        self.boosts = {}
        self.turn_flags = set()
        self.delayed = []
        self.extra_turns = []
        self.extra_combats = 0
        self.spells_in_grave_exile = set()
        self.flashback_until_end = None
        self.no_max_hand = False
        self.draw_count = 0
        self.hand_casts = set()
        self.approach_cast_from_hand = False
        self.surge_spell = None
        self.suspended = []
        self.rebound = []
        self.stolen = []
        self.delayed_returns = []

    def permanent_data(self, p):
        name = self.permanent_name(p)
        d = self.data.get(name, {})
        if getattr(p, "face", 0) and d.get("card_faces"):
            return d["card_faces"][p.face]
        if getattr(p, "copy_nonlegendary", False):
            return dict(d, type_line=d.get("type_line", "").replace("Legendary ", ""))
        return d

    def boost(self, p, power=0, toughness=0, traits=()):
        if self.owner(p) != 0:
            return
        b = self.boosts.setdefault(p.uid, [0, 0, set()])
        b[0] += power
        b[1] += toughness
        b[2].update(traits)
        self.refresh_stats()

    def refresh_stats(self):
        if not hasattr(self, "boosts"):
            return
        board = self.pieces(0)
        for p in board:
            d = self.permanent_data(p)
            if p.kind != "unit":
                continue
            power = int(d.get("power", 0)) if str(d.get("power", 0)).isdigit() else p.base_power
            tough = int(d.get("toughness", 0)) if str(d.get("toughness", 0)).isdigit() else p.base_tough
            if p.token:
                power, tough = p.base_power, p.base_tough
            counters = getattr(p, "plus_counters", 0) - getattr(p, "minus_counters", 0)
            b = self.boosts.get(p.uid, (0, 0, ()))
            p.power, p.tough = power + counters + b[0], tough + counters + b[1]
            p.traits = tuple(set(p.base_traits) | set(b[2]))
            if self.permanent_name(p) == "Storm-Kiln Artist":
                p.power += sum("artifact" in q.card_types for q in board)
            for q in board:
                name = self.permanent_name(q)
                if name == "Vraska, Soul of Stone" and "artifact" in p.card_types:
                    p.traits = tuple(set(p.traits) | {"vigilance"})
                if name == "Naru Meha, Master Wizard" and q is not p and self.has_type(p, "Wizard"):
                    p.power += 1
                    p.tough += 1
                if name == "Wizard's Staff" and q.attached_to == p.uid:
                    p.traits = tuple(set(p.traits) | {"prowess"})

    def queue_ability(self, p, label, fn, *, cast_event=False):
        for _ in range(self.trigger_copies(p, cast_event=cast_event)):
            self.pending_gandalf.append(Pending(label, fn))
            self.note("ability_trigger", card=self.permanent_name(p), ability=label)

    def transform(self, p):
        if self.owner(p) != 0 or len(self.data.get(self.permanent_name(p), {}).get("card_faces", [])) < 2:
            return False
        p.face = 1 - getattr(p, "face", 0)
        d = self.permanent_data(p)
        p.kind = "unit" if "Creature" in d["type_line"] else "walker"
        p.card_types = {t.lower() for t in ("Creature", "Planeswalker", "Artifact", "Enchantment")
                        if t in d["type_line"]}
        p.base_power = int(d.get("power", 0))
        p.base_tough = int(d.get("toughness", 0))
        p.base_traits = tuple(k.lower() for k in d.get("keywords", ())
                              if k.lower() in ("flying", "haste", "vigilance", "trample"))
        if p.kind == "walker":
            p.loyalty = int(d.get("loyalty", 0)) + sum(
                bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()))
                for k in self.cast_this_turn)
        self.note("transform", card=self.permanent_name(p), face=p.face)
        self.refresh_stats()
        return True

    def on_enter(self, p):
        n = self.permanent_name(p)
        if n == "Ashling, Rekindled" and not getattr(p, "face", 0):
            self.queue_ability(p, n, self.loot_one)
        if n == "Stenn, Paranoid Partisan":
            p.chosen_card_type = "Instant"
        if n == "Spellseeker":
            self.queue_ability(p, n, lambda: self.tutor(lambda k:
                bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()))
                and self.data[k]["cmc"] <= 2, "hand"))
        if n == "Naru Meha, Master Wizard":
            def naru():
                targets = [s for s in self.pending_gandalf if s.kind == "spell"
                           and getattr(s, "spell_key", None) and
                           {"Instant", "Sorcery"} & set(spell_type(self.data[s.spell_key]).split())]
                if targets:
                    s = targets[-1]
                    self.copy_fixture_spell(s.spell_key, s.spell_plan)
            self.queue_ability(p, n, naru)
        if n == "Cadric, Soul Kindler":
            return
        for q in self.pieces(0):
            if (self.permanent_name(q) == "Cadric, Soul Kindler" and q is not p
                    and "Legendary" in self.permanent_data(p).get("type_line", "").split()
                    and not p.token):
                def copy(p=p):
                    if self.owner(p) == 0 and self.pay_cost("{1}"):
                        clone = self.put(self.labels[p.uid], token=True)
                        clone.base_traits += ("haste",)
                        self.delayed.append(clone)
                        self.on_enter(clone)
                self.queue_ability(q, "Cadric copy", copy)

    def loot_one(self):
        if self.hand:
            k = min(self.hand, key=lambda n: (self.discard_value(n), n))
            self.hand.remove(k)
            self.graveyard.append(k)
            self.draw("loot")

    def tutor(self, predicate, destination):
        options = [k for k in self.library if predicate(k)]
        if not options:
            return
        k = max(options, key=lambda n: (self.tutor_score(n), -self.data[n]["cmc"], n))
        self.library.remove(k)
        self.r.shuffle(self.library)
        if destination == "top":
            self.library.append(k)
        else:
            self.hand.append(k)
            self.note("access", card=k, source="tutor", source_kind="tutor")

    def tutor_score(self, k):
        if k in ("Blasphemous Act", "Flame of Anor", "Frantic Search", "Jeska's Will"):
            return 8
        if k in ("Swords to Plowshares", "Path to Exile", "Mystical Tutor"):
            return 6
        return 3

    def plan_spell(self, key, stack_spell=None):
        d = self.data[key]
        typ = spell_type(d).split()
        if "Legendary" in typ and not any(
            "Legendary" in self.permanent_data(p).get("type_line", "").split()
            and p.kind in ("unit", "walker") for p in self.pieces(0)):
            return None
        if key in ("Flameshape", "Gleam of Death"):
            return Plan(key, score=5 if key == "Gleam of Death" else 3)
        if key in COUNTERS:
            return self.free_plan(key, stack_spell=stack_spell)
        if key in REMOVAL or key in ("Flame of Anor", "Blasphemous Act"):
            return self.free_plan(key)
        if key in ("Big Score", "Unexpected Windfall", "Stock Up", "Urza's Ruinous Blast"):
            return self.free_plan(key)
        if key == "Expropriate":
            return Plan(key, score=8 + len(self.live()))
        if key == "Sink into Stupor":
            targets = [p for p in self.pieces() if self.owner(p) != 0 and p.kind != "land"
                       and self.legal(p, "bounce", 0)]
            if not targets and stack_spell is None:
                return None
            return Plan(key, targets=(max(targets, key=self.value),) if targets else (stack_spell,), score=6)
        if key == "Olórin's Searing Light":
            return Plan(key, score=5 if any(self.owner(p) for p in self.units()) else 0)
        if key == "Raise the Palisade":
            return Plan(key, score=4) if any(self.owner(p) for p in self.units()) else None
        if key == "Mizzix's Mastery":
            targets = [k for k in self.graveyard if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())]
            return Plan(key, targets=(max(targets, key=self.tutor_score),), score=6) if targets else None
        if key in ("Mystical Tutor", "Solve the Equation"):
            return Plan(key, score=5)
        if key in ("Mnemonic Deluge", "Surge to Victory", "Flashback"):
            opts = [k for k in self.graveyard if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())]
            return Plan(key, targets=(max(opts, key=self.tutor_score),), score=6) if opts else None
        if key == "Karn's Temporal Sundering":
            opts = [p for p in self.pieces() if self.owner(p) != 0 and p.kind != "land"
                    and self.legal(p, "bounce", 0)]
            return Plan(key, targets=(max(opts, key=self.value),) if opts else (), score=8)
        if key == "Akroma's Will":
            commander = any(p.commander for p in self.units(0))
            return Plan(key, modes=("both" if commander else "attack",), score=7)
        if key == "Boros Charm":
            return Plan(key, modes=("damage",), score=4)
        if key in ("Distant Melody", "Harmonized Crescendo", "Frantic Search",
                   "Sea Gate Restoration", "Valakut Awakening", "Jeska's Will",
                   "Improvisation Capstone", "Brainstorm", "Full Throttle",
                   "Inspired Ultimatum", "Insurrection", "Multiversal Incursion",
                   "Nexus of Fate", "Capture of Jingzhou", "Recurring Insight", "Taunt from the Rampart",
                   "Teferi's Protection", "Temporal Manipulation", "Time Stretch", "Time Warp",
                   "Windfall", "World at War", "Step Through", "Approach of the Second Sun"):
            if key == "Step Through":
                opts = sorted(self.units(), key=lambda p: (self.owner(p) != 0, self.value(p)), reverse=True)
                return Plan(key, targets=tuple(opts[:2]), score=5) if len(opts) >= 2 else None
            return Plan(key, score=self.spell_score(key))
        return None

    def spell_score(self, key):
        if key in ("Blasphemous Act", "Raise the Palisade", "Urza's Ruinous Blast"):
            return 4 + sum(self.owner(p) != 0 for p in self.units()) - len(self.units(0))
        if key in ("Distant Melody", "Harmonized Crescendo"):
            return 2 + self.wizard_count()
        if key in ("Jeska's Will", "Improvisation Capstone", "Mizzix's Mastery"):
            return 8
        if key in ("Time Warp", "Temporal Manipulation", "Time Stretch", "Nexus of Fate",
                   "Capture of Jingzhou", "World at War", "Full Throttle"):
            return 5 + len(self.units(0)) / 2
        return 4 + min(3, len(self.hand) / 2)

    def choose_free_spell(self, legal, limit):
        if getattr(self, "policy", None):
            return self.policy(legal, limit)
        plans = [p for k in legal if (p := self.plan_spell(k)) is not None and p.score > 0]
        return max(plans, key=lambda p: (p.score, -self.data[p.card]["cmc"], p.card)).card if plans else None

    def queue_all_cast_triggers(self, key, plan=None):
        typ = set(spell_type(self.data[key]).split())
        instant = bool(typ & {"Instant", "Sorcery"})
        noncreature = "Creature" not in typ
        previous = list(self.cast_this_turn)
        self.cast_this_turn.append(key)
        for p in self.pieces(0):
            n = self.permanent_name(p)
            effects = []
            if instant and n == "Alania, Divergent Storm" and plan:
                category = "Instant" if "Instant" in typ else "Sorcery"
                first = not any(category in spell_type(self.data[k]).split() for k in previous)
                if first:
                    def alania():
                        opponents = [i for i in self.live() if i]
                        if opponents:
                            self.players[min(opponents, key=self.threat)].stock += 1
                            self.copy_fixture_spell(key, plan)
                    effects.append(alania)
            if instant and n in ("Archmage Emeritus", "Archmage of Runes", "Niv-Mizzet, Parun"):
                effects.append(lambda n=n: self.draw(n))
            if instant and n == "Storm-Kiln Artist":
                effects.append(self.put_treasure)
            if instant and n == "Adeliz, the Cinder Wind":
                effects.append(self.pump_wizards)
            if instant and n == "Balmor, Battlemage Captain":
                effects.append(lambda: self.pump_team(1, 0, trample=True))
            if instant and n == "Veyran, Voice of Duality":
                effects.append(lambda p=p: self.boost(p, 1, 1))
            if noncreature and n in ("Gandalf, Goblins' Bane", "Vivi Ornitier"):
                def ping(p=p, n=n):
                    if n == "Vivi Ornitier":
                        p.plus_counters = getattr(p, "plus_counters", 0) + 1
                        self.refresh_stats()
                    else:
                        self.boost(p, 1, 1)
                    for i in self.live():
                        if i:
                            self.players[i].life -= 1
                    self.check()
                effects.append(ping)
            if noncreature and n == "Jeskai Ascendancy":
                effects.extend([lambda: self.pump_team(1, 1, untap=True), self.loot_one])
            if noncreature and n == "Vraska, Soul of Stone":
                effects.append(self.put_sculpture)
            if noncreature and n == "Whirlwind of Thought":
                effects.append(lambda: self.draw("Whirlwind of Thought"))
            if noncreature and n == "Kykar, Wind's Fury":
                effects.append(lambda: self.make_token("Spirit", 1, 1, ("flying",)))
            if noncreature and n == "Kykar, Zephyr Awakener":
                def kykar(p=p):
                    opts = [q for q in self.units(0) if q is not p and self.permanent_name(q) == "Spellseeker"]
                    if opts:
                        q = opts[0]
                        name = self.labels[q.uid]
                        self.remove(q, "exile", "Kykar blink", 0)
                        self.delayed_returns.append(name)
                    else:
                        self.make_token("Spirit", 1, 1, ("flying",)
                        )
                effects.append(kykar)
            if instant and n == "Talrand, Sky Summoner":
                effects.append(lambda: self.make_token("Drake", 2, 2, ("flying",)))
            if noncreature and n == "Hermes, Overseer of Elpis":
                effects.append(lambda: self.make_token("Bird", 1, 1, ("flying", "vigilance")))
            if len(previous) == 1 and n == "Jori En, Ruin Diver":
                effects.append(lambda: self.draw("Jori En"))
            prior_instants = sum(bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()))
                                 for k in previous)
            if instant and n == "Double Vision" and prior_instants == 0 and plan:
                effects.append(lambda: self.copy_fixture_spell(key, plan))
            if instant and n == "Thousand-Year Storm" and prior_instants and plan:
                effects.append(lambda count=prior_instants: self.copy_fixture_spell(key, plan, count))
            if noncreature and n == "The Emperor of Palamecia" and not getattr(p, "face", 0):
                if getattr(self, "last_mana_spent", 0) >= 4:
                    def emperor(p=p):
                        p.plus_counters = getattr(p, "plus_counters", 0) + 1
                        if p.plus_counters >= 3:
                            self.transform(p)
                    effects.append(emperor)
            if instant and n == "Ral, Monsoon Mage" and not getattr(p, "face", 0) and self.active == 0:
                def ral(p=p):
                    if self.r.randrange(2):
                        if self.owner(p) == 0 and not getattr(p, "face", 0):
                            # Ral returns as a new transformed permanent.
                            self.players[0].board.remove(p)
                            q = self.put("Ral, Monsoon Mage")
                            self.transform(q)
                    else:
                        self.players[0].life -= 1
                effects.append(ral)
            if noncreature and n == "Prowess" :
                pass
            if noncreature and "prowess" in {k.lower() for k in self.permanent_data(p).get("keywords", ())}:
                effects.append(lambda p=p: self.boost(p, 1, 1))
            if instant and n == "Raff, Weatherlight Stalwart":
                def raff():
                    available = sorted((q for q in self.units(0) if not q.tapped), key=lambda q: q.power)
                    if len(available) >= 2:
                        for q in available[:2]:
                            q.tapped = True
                        self.draw("Raff")
                effects.append(raff)
            if instant and n == "Gandalf the Grey":
                effects.append(lambda p=p: self.grey_mode(p, key, plan))
            if instant and n == "Gale, Waterdeep Prodigy" and key in self.hand_casts:
                effects.append(lambda key=key: self.gale_replay(key))
            if noncreature and n == "Krile Baldesion" and ("krile", p.uid) not in self.turn_flags:
                self.turn_flags.add(("krile", p.uid))
                def krile(key=key):
                    opts = [k for k in self.graveyard if "Creature" in spell_type(self.data[k]).split()
                            and self.data[k]["cmc"] == self.data[key]["cmc"]]
                    if opts:
                        k = max(opts, key=self.tutor_score)
                        self.graveyard.remove(k)
                        self.hand.append(k)
                effects.append(krile)
            if n == "Venat, Heart of Hydaelyn" and "Legendary" in typ and ("venat", p.uid) not in self.turn_flags:
                self.turn_flags.add(("venat", p.uid))
                effects.append(lambda: self.draw("Venat"))
            for effect in effects:
                self.queue_ability(p, n, effect, cast_event=instant)

    def make_token(self, name, power, toughness, traits=()):
        p = self.add(0, "unit", power, toughness, traits, token=True)
        self.labels[p.uid] = "@" + name
        p.extra_types = (name,)
        return p

    def pump_team(self, power, tough, *, trample=False, untap=False):
        for p in self.units(0):
            if untap:
                p.tapped = False
            self.boost(p, power, tough, ("trample",) if trample else ())

    def pump_wizards(self):
        for p in self.units(0):
            if self.has_type(p, "Wizard"):
                self.boost(p, 1, 1)

    def start_main_effects(self):
        for p in self.pieces(0):
            n = self.permanent_name(p)
            if n == "Kaza, Roil Chaser" and not p.tapped:
                pass

    def attack_effects(self, attacks):
        for p, _ in attacks:
            if self.has_type(p, "Bird"):
                for q in self.pieces(0):
                    if self.permanent_name(q) == "Hermes, Overseer of Elpis" and ("hermes", q.uid) not in self.turn_flags:
                        self.turn_flags.add(("hermes", q.uid))
                        def scry_birds():
                            for _ in range(2):
                                self.scry_or_surveil()
                        self.queue_ability(q, "Hermes scry", scry_birds)
            if self.permanent_name(p) == "The Emperor of Palamecia" and getattr(p, "face", 0):
                def starfall():
                    amount = sum(not ({"Creature", "Land"} & set(spell_type(self.data[k]).split()))
                                 for k in self.graveyard if k in self.data)
                    for i in self.live():
                        if i:
                            self.players[i].life -= amount
                    self.check()
                self.queue_ability(p, "Starfall", starfall)

    def on_departure(self, p, name, mode):
        if mode in ("destroy", "die", "sacrifice") and "Illusion" in (
                tuple(getattr(p, "extra_types", ())) + tuple(self.permanent_data(p).get("type_line", "").split())):
            for q in self.pieces(0):
                if self.permanent_name(q) == "Minn, Wily Illusionist":
                    power = p.power
                    def minn(power=power):
                        opts = [k for k in self.hand if self.data[k]["cmc"] <= power and
                                not {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())]
                        if opts:
                            k = max(opts, key=self.tutor_score)
                            self.hand.remove(k)
                            if "Land" in spell_type(self.data[k]).split():
                                self.play_land_face(k)
                            else:
                                u = self.put(k)
                                self.on_enter(u)
                    self.queue_ability(q, "Minn death", minn)

    def cleanup_effects(self):
        for p in list(self.delayed):
            if self.owner(p) == 0:
                self.remove(p, "sacrifice", "end_step", 0)
        self.delayed.clear()
        self.boosts.clear()
        self.turn_flags.clear()
        for p in self.pieces(0):
            p.attacked_turn = False
        self.refresh_stats()

    def resolve_fixture_spell(self, key, plan, *, copy=False):
        # The shared copy machinery calls this entry point.
        self.resolve_spell(key, plan)

    def resolve_spell(self, key, plan):
        if key == "Flameshape":
            for _ in range(min(2, len(self.library))):
                k = self.library.pop()
                self.exile.append(k)
                self.flameshape_exile.append(k)
        elif key == "Gleam of Death":
            for _ in range(min(6, len(self.library))):
                k = self.library.pop()
                if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()):
                    self.hand.append(k)
                    self.note("access", card=k, source=key, source_kind="selection")
                else:
                    self.graveyard.append(k)
        elif key in ("Big Score", "Unexpected Windfall"):
            self.draw_n(2, key)
            for _ in range(2):
                self.put_treasure()
        elif key == "Frantic Search":
            self.draw_n(2, key)
            self.discard_n(2)
            lands = sorted(self.own_lands(), key=lambda p: not p.tapped)
            for p in lands[:3]:
                p.tapped = False
        elif key == "Stock Up":
            cards = [self.library.pop() for _ in range(min(5, len(self.library)))]
            selected = sorted(cards, key=lambda k: (self.tutor_score(k), -self.data[k]["cmc"]), reverse=True)[:2]
            self.hand.extend(selected)
            for k in selected:
                self.note("access", card=k, source=key, source_kind="selection")
            self.library[0:0] = [k for k in cards if k not in selected]
        elif key in ("Distant Melody", "Harmonized Crescendo"):
            self.draw_n(sum(self.has_type(p, "Wizard") for p in self.pieces(0)), key)
        elif key == "Sea Gate Restoration":
            self.draw_n(len(self.hand) + 1, key)
            self.no_max_hand = True
        elif key == "Valakut Awakening":
            count = max(0, len(self.hand) - 2)
            for k in sorted(self.hand, key=self.discard_value, reverse=True)[:count]:
                self.hand.remove(k)
                self.library.insert(0, k)
            self.draw_n(count + 1, key)
        elif key == "Flame of Anor":
            for mode, target in zip(plan.modes, plan.targets):
                if mode == "draw":
                    self.draw_n(2, key)
                elif mode == "artifact" and self.owner(target) is not None and self.legal(target, "destroy", 0):
                    self.remove(target, "destroy", key, 0)
                elif mode == "damage":
                    self.deal_to_piece(target, 5, key)
        elif key in ("Path to Exile", "Swords to Plowshares"):
            p = plan.targets[0]
            owner, power = self.owner(p), p.power
            if owner is not None and self.legal(p, "exile", 0):
                self.remove(p, "exile", key, 0)
                if key == "Swords to Plowshares":
                    self.players[owner].life += max(0, power)
                elif owner:
                    self.players[owner].lands += 1
        elif key == "Blasphemous Act":
            for p in self.units():
                p.damage += 13
            self.remove_many([(p, "destroy", key, 0) for p in self.units() if p.damage >= p.tough])
        elif key == "Urza's Ruinous Blast":
            self.remove_many([(p, "exile", key, 0) for p in self.pieces()
                if p.kind != "land" and "Legendary" not in self.permanent_data(p).get("type_line", "").split()])
        elif key == "Raise the Palisade":
            self.remove_many([(p, "bounce", key, 0) for p in self.units() if not self.has_type(p, "Wizard")])
        elif key == "Olórin's Searing Light":
            mastery = sum(bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()))
                          for k in self.graveyard if k in self.data) >= 2
            for i in self.live():
                if not i:
                    continue
                units = self.units(i)
                if units:
                    p = max(units, key=lambda p: p.power)
                    power = p.power
                    self.remove(p, "exile", key, 0)
                    if mastery:
                        self.players[i].life -= max(0, power)
            self.check()
        elif key == "Jeskai Revelation":
            if plan.targets and self.owner(plan.targets[0]) is not None:
                self.remove(plan.targets[0], "bounce", key, 0)
            self.damage_opponent(4, key)
            for _ in range(2):
                self.make_token("Monk", 1, 1, ("prowess",))
            self.draw_n(2, key)
            self.players[0].life += 4
        elif key == "Mystical Tutor":
            self.tutor(lambda k: bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())), "top")
        elif key == "Solve the Equation":
            self.tutor(lambda k: bool({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())), "hand")
        elif key == "Jeska's Will":
            opponents = [i for i in self.live() if i]
            commander = any(p.commander for p in self.units(0))
            target = max(opponents, key=lambda i: self.players[i].stock) if opponents else None
            mana = self.players[target].stock if target is not None else 0
            if commander or mana >= 3:
                self.mana_pool.extend("R" * mana)
            if commander or mana < 3:
                # Exile permission lasts through the current turn.
                for _ in range(min(3, len(self.library))):
                    self.playable_exile.append(self.library.pop())
        elif key == "Mizzix's Mastery":
            if plan.targets:
                k = plan.targets[0]
                if k in self.graveyard:
                    self.graveyard.remove(k)
                    self.exile.append(k)
                    self.cast_permitted_copy(k)
        elif key == "Sink into Stupor":
            if plan.targets and hasattr(plan.targets[0], "uid") and self.owner(plan.targets[0]) is not None:
                self.remove(plan.targets[0], "bounce", key, 0)
        elif key in COUNTERS:
            # The abstract opponent supplies the countered spell via the response window.
            self.note("counter_resolved", card=key)
        elif key in ("Time Warp", "Temporal Manipulation", "Capture of Jingzhou", "Nexus of Fate"):
            self.extra_turns.append(0)
        elif key == "Time Stretch":
            self.extra_turns.extend((0, 0))
        elif key == "Karn's Temporal Sundering":
            self.extra_turns.append(0)
            if plan.targets and self.owner(plan.targets[0]) is not None:
                self.remove(plan.targets[0], "bounce", key, 0)
        elif key in ("Full Throttle", "World at War"):
            self.extra_combats += 2 if key == "Full Throttle" else 1
        elif key == "Akroma's Will":
            traits = ("flying", "vigilance", "double")
            if "both" in plan.modes:
                traits += ("lifelink", "indestructible", "protection_colors")
            for p in self.units(0):
                self.boost(p, traits=traits)
        elif key == "Boros Charm":
            self.damage_opponent(4, key)
        elif key == "Brainstorm":
            self.draw_n(3, key)
            for k in sorted(self.hand, key=self.discard_value, reverse=True)[:2]:
                self.hand.remove(k)
                self.library.append(k)
        elif key in ("Inspired Ultimatum",):
            self.players[0].life += 5
            self.damage_opponent(5, key)
            self.draw_n(5, key)
        elif key == "Insurrection":
            self.stolen = []
            for p in list(self.units()):
                owner = self.owner(p)
                if owner:
                    self.players[owner].board.remove(p)
                    self.players[0].board.append(p)
                    self.stolen.append((p, owner))
                p.tapped = False
                self.boost(p, traits=("haste",))
        elif key == "Multiversal Incursion":
            for p in list(self.units(0)):
                if not p.token:
                    clone = self.make_token("Copy", p.power, p.tough, p.traits)
                    clone.copy_name = self.permanent_name(p)
                    clone.copy_nonlegendary = True
                    clone.base_power, clone.base_tough = p.base_power, p.base_tough
                    self.on_enter(clone)
        elif key == "Recurring Insight":
            opponents = [i for i in self.live() if i]
            if opponents:
                self.draw_n(max(self.players[i].stock for i in opponents), key)
        elif key == "Windfall":
            size = max([len(self.hand)] + [self.players[i].stock for i in self.live() if i])
            self.discard_n(len(self.hand))
            for i in self.live():
                if i:
                    self.players[i].stock = size
            self.draw_n(size, key)
        elif key == "Step Through":
            targets = sorted(self.units(), key=lambda p: (self.owner(p) != 0, self.value(p)), reverse=True)[:2]
            for p in targets:
                self.remove(p, "bounce", key, 0)
        elif key == "Flashback":
            if plan.targets:
                self.flashback_until_end = plan.targets[0]
        elif key == "Mnemonic Deluge":
            if plan.targets:
                k = plan.targets[0]
                if k in self.graveyard:
                    self.graveyard.remove(k)
                    self.exile.append(k)
                    for _ in range(3):
                        self.cast_permitted_copy(k)
        elif key == "Approach of the Second Sun":
            if getattr(self, "approach_cast_from_hand", False):
                self.winner, self.reason = 0, "Approach of the Second Sun"
            else:
                self.players[0].life += 7
                self.library.insert(max(0, len(self.library) - 6), key)
                self.spells_in_grave_exile.add(key)
        elif key == "Taunt from the Rampart":
            self.cant_block_until_turn = self.players[0].turns + 1
        elif key == "Teferi's Protection":
            self.protected_until = self.players[0].turns + 1
            for p in self.pieces(0):
                p.phased = True
        elif key == "Surge to Victory":
            if plan.targets:
                k = plan.targets[0]
                if k in self.graveyard:
                    self.graveyard.remove(k)
                    self.exile.append(k)
                    for p in self.units(0):
                        self.boost(p, int(self.data[k]["cmc"]), 0)
                    self.surge_spell = k
        elif key == "Expropriate":
            # Scenario assumption: our vote is time; each opponent votes money.
            # Votes do not target. Choose one permanent owned by each money voter.
            self.extra_turns.append(0)
            self.note("expropriate_vote", player=0, vote="time")
            for i in self.live():
                if i == 0:
                    continue
                self.note("expropriate_vote", player=i, vote="money")
                options = self.pieces(i)
                if not options:
                    continue
                p = max(options, key=lambda q: (self.value(q), -q.uid))
                self.players[i].board.remove(p)
                self.players[0].board.append(p)
                # The opponent model has no card text. Preserve its exposed
                # characteristics in a synthetic data entry for our board.
                name = "@expropriate-" + str(p.uid)
                self.data[name] = dict(name=name, type_line={
                    "unit": "Creature", "land": "Land", "walker": "Planeswalker"
                }.get(p.kind, "Artifact"), power=str(p.base_power),
                    toughness=str(p.base_tough), keywords=list(p.base_traits),
                    cmc=0, mana_cost="")
                self.labels[p.uid] = name
                self.note("expropriate_control", player=i, permanent=p.uid, kind=p.kind)
            self.note("expropriate_exile", card=key)
        elif key in ("Improvisation Capstone", "Aminatou's Augury", "Call Forth the Tempest"):
            self.resolve_exile_spell(key)
        else:
            raise NotImplementedError("Spell resolution: " + key)
        self.refresh_stats()
        self.check()

    def draw_n(self, count, source):
        for _ in range(max(0, count)):
            if not self.players[0].alive:
                break
            self.draw(source)

    def discard_n(self, count):
        for _ in range(min(count, len(self.hand))):
            k = min(self.hand, key=lambda n: (self.discard_value(n), n))
            self.hand.remove(k)
            self.graveyard.append(k)

    def damage_opponent(self, amount, source):
        foes = [i for i in self.live() if i]
        if foes:
            i = min(foes, key=lambda i: self.players[i].life)
            self.players[i].life -= amount
            self.note("spell_damage", card=source, player=i, amount=amount)
            self.check()

    def deal_to_piece(self, p, amount, source):
        if self.owner(p) is None or not self.legal(p, "damage", 0):
            return
        p.damage += amount
        if p.damage >= p.tough:
            self.remove(p, "destroy", source, 0)

    def cast_permitted_copy(self, key):
        # A copy of a card is cast, so cast triggers apply.
        if self.plan_spell(key) is None:
            return False
        self.hand.append(key)
        ok = self.cast_from_hand(key, free=True, origin="copy")
        if not ok:
            self.hand.remove(key)
        return ok

    def resolve_exile_spell(self, key):
        if key == "Aminatou's Augury":
            cards = [self.library.pop() for _ in range(min(8, len(self.library)))]
            lands = [k for k in cards if "Land" in spell_type(self.data[k]).split()]
            if lands:
                chosen = lands[0]
                cards.remove(chosen)
                self.play_land_face(chosen, pay_life=False)
        else:
            cards = []
            total = 0
            threshold = 4 if key == "Improvisation Capstone" else 8
            while self.library and total < threshold:
                k = self.library.pop()
                cards.append(k)
                if "Land" not in spell_type(self.data[k]).split():
                    total += int(self.data[k]["cmc"])
                if key == "Call Forth the Tempest" and "Land" not in spell_type(self.data[k]).split():
                    break
        self.exile.extend(cards)
        for k in cards:
            types = set(spell_type(self.data[k]).split())
            if "Land" in types or k not in self.exile:
                continue
            self.exile.remove(k)
            self.playable_exile.append(k)
            if {"Instant", "Sorcery"} & types:
                ok = self.cast_from_hand(k, free=True, origin="exile")
            else:
                ok = self.cast_permanent(k, free=True)
            if not ok:
                self.playable_exile.remove(k)
                self.exile.append(k)
        if key == "Call Forth the Tempest":
            amount = sum(int(self.data[k]["cmc"]) for k in self.cast_this_turn if k != key)
            for p in list(self.units()):
                if self.owner(p):
                    self.deal_to_piece(p, amount, key)

    def cleanup_effects(self):
        for p in list(self.delayed):
            if self.owner(p) == 0:
                self.remove(p, "sacrifice", "end_step", 0)
        self.delayed.clear()
        self.boosts.clear()
        self.turn_flags.clear()
        self.spells_in_grave_exile.clear()
        self.flashback_until_end = None
        if hasattr(self, "ral_free_exile"):
            self.ral_free_exile.clear()
        self.playable_exile = []
        for p, owner in getattr(self, "stolen", []):
            if self.owner(p) == 0:
                self.players[0].board.remove(p)
                self.players[owner].board.append(p)
        self.stolen = []
        for name in self.delayed_returns:
            if name in self.exile:
                self.exile.remove(name)
                p = self.put(name)
                self.on_enter(p)
        self.delayed_returns.clear()
        self.resolve_gandalf_triggers()
        for p in self.pieces(0):
            p.attacked_turn = False
        self.refresh_stats()

    def alandra_pump(self):
        for p in self.units(0):
            if self.permanent_name(p) == "Alandra, Sky Dreamer" or self.has_type(p, "Drake"):
                self.boost(p, len(self.hand), len(self.hand))

    def grey_mode(self, p, key, plan):
        used = getattr(p, "grey_modes", set())
        if "damage" not in used:
            used.add("damage")
            self.damage_all(3, "Gandalf the Grey")
        elif "copy" not in used and plan:
            used.add("copy")
            self.copy_fixture_spell(key, plan)
        elif "tap" not in used:
            used.add("tap")
            targets = [q for q in self.pieces() if self.owner(q) != 0 and not q.tapped]
            if targets:
                max(targets, key=self.value).tapped = True
        elif "top" not in used:
            used.add("top")
            if self.owner(p) == 0:
                self.remove(p, "bounce", "Gandalf the Grey", 0)
                if "Gandalf the Grey" in self.hand:
                    self.hand.remove("Gandalf the Grey")
                    self.library.append("Gandalf the Grey")
        p.grey_modes = used

    def damage_all(self, amount, source):
        for i in self.live():
            if i:
                self.players[i].life -= amount
        self.note("damage_all", card=source, amount=amount)
        self.check()

    def gale_replay(self, key):
        kind = "Sorcery" if "Instant" in spell_type(self.data[key]).split() else "Instant"
        options = [k for k in self.graveyard if kind in spell_type(self.data[k]).split()
                   and self.plan_spell(k)]
        if options:
            k = max(options, key=self.tutor_score)
            self.graveyard.remove(k)
            self.hand.append(k)
            if not self.cast_from_hand(k, free=False, origin="grave"):
                self.hand.remove(k)
                self.graveyard.append(k)
