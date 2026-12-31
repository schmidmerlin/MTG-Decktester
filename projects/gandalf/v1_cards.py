"""Rules and pilot choices needed by the Legendary Aggro V1 list."""
from .rules import Pending, spell_type
from .spell_policy import Plan

EXTRA_SPELLS = {"Path of the Pyromancer", "Great Train Heist", "Savage Beating",
                "Wheel of Fortune", "Tolarian Winds", "High Tide", "Silence",
                "Personal Tutor", "Chart a Course", "Sundering Eruption"}


class V1Cards:
    def initialize_effects(self):
        super().initialize_effects()
        self.massimo_links = {}
        self.surge_spell = None
        self.surge_grants = set()
        self.silenced = False
        self.high_tides = 0
        self.heist_targets = []
        self.sygg_draw = {}
        self.no_nonflying_blocks = False
        self.restricted_mana = []
        self.ral_discount = 0
        self.ral_free_exile = set()

    def land_sources(self):
        from .mana import Source, TYPES
        sources = super().land_sources()
        if not self.high_tides:
            return sources
        islands = {p.uid for p in self.own_lands()
                   if "Island" in TYPES.get(self.land_name(p), set())}
        return [Source(s.key, tuple(out + "U" * self.high_tides for out in s.outputs),
                       s.restriction, s.life) if s.key in islands else s for s in sources]

    def spell_reduction(self, card):
        return super().spell_reduction(card) + (self.ral_discount
            if {"Instant", "Sorcery"} & set(spell_type(self.data[card]).split()) else 0)

    def eligible_mana(self, card):
        if not card or card not in self.data:
            return []
        types = set(spell_type(self.data[card]).split())
        return [(color, rule) for color, rule in self.restricted_mana
                if (rule == "large" and self.data[card]["cmc"] >= 4
                    or rule == "noncreature" and "Creature" not in types)]

    def pay_cost(self, printed, *, free=False, x=0, tax=0, reduction=0, card=None):
        if card == "Emry, Lurker of the Loch":
            reduction += sum("artifact" in p.card_types for p in self.pieces(0))
        extra = self.eligible_mana(card)
        original = list(self.mana_pool)
        self.mana_pool.extend(c for c, _ in extra)
        ok = super().pay_cost(printed, free=free, x=x, tax=tax, reduction=reduction, card=card)
        if not ok:
            self.mana_pool[:] = original
            return False
        # Keep unspent restricted mana separate from the ordinary pool.
        for item in extra:
            color, _ = item
            if color in self.mana_pool:
                self.mana_pool.remove(color)
            else:
                self.restricted_mana.remove(item)
        return True

    def can_pay(self, printed, *, card=None, tax=0, reduction=0):
        if card == "Emry, Lurker of the Loch":
            reduction += sum("artifact" in p.card_types for p in self.pieces(0))
        extra = self.eligible_mana(card)
        self.mana_pool.extend(c for c, _ in extra)
        try:
            return super().can_pay(printed, card=card, tax=tax, reduction=reduction)
        finally:
            if extra:
                del self.mana_pool[-len(extra):]

    def ashling_mana_color(self):
        # Evaluate only visible cards and legally spendable mana.
        old = list(self.restricted_mana)
        scores = []
        for color in "WUR":
            self.restricted_mana[:] = old + [(color, "large")] * 2
            playable = [k for k in self.hand if self.data[k]["cmc"] >= 4
                        and {"Instant", "Sorcery", "Creature", "Artifact", "Enchantment"} & set(spell_type(self.data[k]).split())]
            score = sum(1 + self.data[k]["cmc"] / 10 for k in playable
                        if self.can_pay(self.data[k].get("mana_cost", ""), card=k,
                                        reduction=self.spell_reduction(k)))
            scores.append((score, color == "R", color))
        self.restricted_mana[:] = old
        return max(scores)[2]

    def keep_ashling_wizard(self):
        """Prefer the Wizard face when it preserves a Gandalf casting window."""
        from .rules import GANDALF
        from .playable import ADVENTURES

        gandalf_present = any(self.permanent_name(p) == GANDALF for p in self.pieces(0))
        if not gandalf_present and not self.command:
            return False
        limit = 2 * self.wizard_count(legendary=True)
        lower = limit - 2
        for k in self.hand:
            if ({"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())
                    and lower < self.data[k]["cmc"] <= limit):
                return True
            if k in ADVENTURES and lower < ADVENTURES[k][1] <= limit:
                return True
        # With Gandalf on the battlefield, favour keeping the higher ceiling
        # for cards drawn before combat as well.
        return gandalf_present

    def ashling_start(self):
        for p in list(self.pieces(0)):
            if self.permanent_name(p) != "Ashling, Rekindled":
                continue
            if getattr(p, "face", 0):
                self.restricted_mana.extend([(self.ashling_mana_color(), "large")] * 2)
                if (not self.keep_ashling_wizard()
                        and self.can_pay("{R}") and self.pay_cost("{R}")):
                    self.transform(p)
                    self.queue_ability(p, "Ashling loot", self.loot_one)
            elif self.can_pay("{U}") and self.pay_cost("{U}"):
                self.transform(p)
                self.restricted_mana.extend([(self.ashling_mana_color(), "large")] * 2)

    def try_accelerate(self):
        if super().try_accelerate():
            return True
        for p in self.units(0):
            if self.permanent_name(p) != "The Emperor of Palamecia" or getattr(p, "face", 0) or not self.tap_ability_ready(p):
                continue
            for color in "UR":
                self.restricted_mana.append((color, "noncreature"))
                if any(k in self.data and self.can_pay(self.data[k].get("mana_cost", ""), card=k)
                       for k in self.hand if "Land" not in spell_type(self.data[k]).split()
                       and "Creature" not in spell_type(self.data[k]).split()):
                    p.tapped = True
                    return True
                self.restricted_mana.pop()
        return False

    def before_combat(self, active):
        if active == 0:
            self.restricted_mana.clear()
        super().before_combat(active)
        if active != 0 or self.winner is not None:
            return
        for key in ("Great Train Heist",):
            if key not in self.hand or len(self.units(0)) < 2:
                continue
            plan = self.plan_spell(key)
            if plan and self.cast_from_hand(key):
                self.resolve_gandalf_triggers()

    def after_attackers(self, active, attacks):
        super().after_attackers(active, attacks)
        if (active == 0 and attacks and self.winner is None and "Savage Beating" in self.hand
                and self.cast_from_hand("Savage Beating")):
            self.resolve_gandalf_triggers()

    def hold_spell(self, key):
        if key in ("Savage Beating", "Great Train Heist") and self.phase == "main":
            return True
        return super().hold_spell(key)

    def plan_spell(self, key, stack_spell=None):
        if key not in EXTRA_SPELLS:
            return super().plan_spell(key, stack_spell)
        if key == "Savage Beating":
            if self.phase != "combat" or self.active != 0:
                return None
            if self.can_pay("{1}{R}"):
                modes = ("double", "combat")
            else:
                tapped = sum(p.power for p in self.units(0) if p.tapped)
                untapped = sum(p.power for p in self.units(0) if not p.tapped)
                modes = ("combat",) if tapped > untapped else ("double",)
            return Plan(key, modes=modes, score=9)
        if key == "Great Train Heist":
            if self.phase == "combat" and self.active == 0 and self.can_pay("{2}{R}"):
                return Plan(key, modes=("combat",), score=9)
            if self.can_pay("{2}"):
                return Plan(key, modes=("strike",), score=5)
            opponents = [i for i in self.live() if i]
            return Plan(key, modes=("treasure",), targets=(min(opponents, key=lambda i: self.players[i].life),), score=3) if opponents and self.can_pay("{R}") else None
        if key == "Personal Tutor":
            return Plan(key, score=5) if any("Sorcery" in spell_type(self.data[k]).split() for k in self.library) else None
        if key == "Sundering Eruption":
            opponents = [i for i in self.live() if i and self.players[i].lands]
            if opponents:
                return Plan(key, targets=(max(opponents, key=lambda i: self.players[i].lands),), score=3)
            return None
        if key == "Silence":
            return Plan(key, score=3) if self.active == 0 else None
        if key == "High Tide":
            return Plan(key, score=4) if any(self.land_name(p) in ("Island", "Tundra", "Volcanic Island", "Hallowed Fountain", "Steam Vents", "Raugrin Triome", "Turbulent Shore", "Turbulent Springs", "Mystic Sanctuary") for p in self.own_lands()) else None
        return Plan(key, score=4 + min(4, len(self.hand) / 2))

    def prepare_v1_plan(self, key, plan, *, free, cost, reduction):
        base = "" if free else cost
        if key == "Mizzix's Mastery" and not free:
            spells = [k for k in self.graveyard
                      if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())]
            if len(spells) >= 3 and self.can_pay("{5}{R}{R}{R}", card=key, reduction=reduction):
                return Plan(key, modes=("overload",), targets=tuple(spells), score=12)
        if key == "Savage Beating":
            modes = ("double", "combat") if self.can_pay(base + "{1}{R}", reduction=reduction, card=key) else plan.modes
            return Plan(key, modes=modes, score=plan.score)
        if key != "Great Train Heist":
            return plan
        modes, targets, extra = [], [], ""
        opponents = [i for i in self.live() if i]
        options = []
        if self.phase == "combat" and self.active == 0:
            options.append(("combat", "{2}{R}"))
        options.append(("strike", "{2}"))
        if opponents:
            options.append(("treasure", "{R}"))
        for mode, price in options:
            if self.can_pay(base + extra + price, reduction=reduction, card=key):
                modes.append(mode)
                extra += price
                if mode == "treasure":
                    targets.append(min(opponents, key=lambda i: self.players[i].life))
        if not modes:
            return None
        return Plan(key, modes=tuple(modes), targets=tuple(targets), score=plan.score)

    def additional_v1_cost(self, key, plan):
        if key == "Great Train Heist":
            return "".join({"combat": "{2}{R}", "strike": "{2}", "treasure": "{R}"}[m] for m in plan.modes)
        if key == "Savage Beating" and len(plan.modes) == 2:
            return "{1}{R}"
        return ""

    def resolve_spell(self, key, plan):
        if key == "Path of the Pyromancer":
            n = len(self.hand)
            self.discard_n(n)
            self.mana_pool.extend("R" * n)
            self.draw_n(n + 1, key)
            # In a normal Commander game there is no planar deck.
        elif key in ("Wheel of Fortune", "Tolarian Winds"):
            n = 7 if key == "Wheel of Fortune" else len(self.hand)
            self.discard_n(len(self.hand))
            if key == "Wheel of Fortune":
                for i in self.live():
                    if i:
                        self.players[i].stock = 7
                        self.opponent_draws(i, 7)
            self.draw_n(n, key)
        elif key == "Chart a Course":
            self.draw_n(2, key)
            if not any(getattr(p, "attacked_turn", False) for p in self.units(0)):
                self.discard_n(1)
        elif key == "Mizzix's Mastery" and "overload" in plan.modes:
            spells = [k for k in plan.targets if k in self.graveyard]
            for k in spells:
                self.graveyard.remove(k)
                self.exile.append(k)
            for k in spells:
                self.cast_permitted_copy(k)
        elif key == "Personal Tutor":
            self.tutor(lambda k: "Sorcery" in spell_type(self.data[k]).split(), "top")
        elif key == "High Tide":
            self.high_tides += 1
        elif key == "Silence":
            self.silenced = True
        elif key in ("Great Train Heist", "Savage Beating"):
            for mode in plan.modes:
                if mode == "combat":
                    for p in self.units(0):
                        p.tapped = False
                    self.extra_combats += 1
                elif mode == "double":
                    for p in self.units(0):
                        self.boost(p, traits=("double",))
                elif mode == "strike":
                    for p in self.units(0):
                        self.boost(p, 1, traits=("first",))
                elif mode == "treasure":
                    self.heist_targets.extend(plan.targets)
        elif key == "Sundering Eruption":
            # Opponent lands are abstract. Assume a basic replacement is available.
            if plan.targets:
                self.note("land_destroy", player=plan.targets[0], replacement="tapped_basic")
            self.no_nonflying_blocks = True
        else:
            return super().resolve_spell(key, plan)
        self.refresh_stats()
        self.check()

    def on_enter(self, p):
        super().on_enter(p)
        name = self.permanent_name(p)
        if name == "Stenn, Paranoid Partisan":
            choices = ("Instant", "Sorcery", "Artifact", "Enchantment", "Planeswalker")
            p.chosen_card_type = max(choices, key=lambda typ: sum(
                typ in spell_type(self.data[k]).split() for k in self.hand))
        if name == "Emry, Lurker of the Loch":
            def mill():
                for _ in range(min(4, len(self.library))):
                    self.graveyard.append(self.library.pop())
            self.queue_ability(p, name, mill)
        if name == "Massimo, the Magician":
            self.massimo_enter(p)
        else:
            for q in self.pieces(0):
                if self.permanent_name(q) == "Massimo, the Magician" and p.kind == "unit":
                    self.massimo_enter(p, q)
        if name == "Sygg, Wanderwine Wisdom" and not getattr(p, "face", 0):
            self.sygg_enter(p)

    def massimo_enter(self, creature, source=None):
        source = source or creature
        opts = [k for k in self.graveyard if self.data[k]["cmc"] == 1
                and {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())]
        if not opts:
            return
        k = max(opts, key=self.tutor_score)
        def link():
            if k in self.graveyard:
                self.graveyard.remove(k)
                self.exile.append(k)
                self.massimo_links.setdefault(creature.uid, []).append(k)
        self.queue_ability(source, "Massimo link", link)

    def sygg_enter(self, p):
        opts = self.units(0)
        if opts:
            target = max(opts, key=lambda q: ("flying" in q.traits, q.power))
            self.queue_ability(p, "Sygg draw on hit",
                               lambda: self.sygg_draw.setdefault(target.uid, []).append(self.players[0].turns)
                               if self.owner(target) == 0 else None)

    def start_main_effects(self):
        super().start_main_effects()
        self.ashling_start()
        for p in list(self.pieces(0)):
            if self.permanent_name(p) == "Sygg, Wanderwine Wisdom":
                cost = "{U}" if getattr(p, "face", 0) else "{W}"
                if self.can_pay(cost) and self.pay_cost(cost):
                    self.transform(p)
                    if getattr(p, "face", 0):
                        target = max(self.units(0), key=lambda q: q.power, default=None)
                        if target:
                            self.queue_ability(p, "Sygg protection", lambda target=target:
                                self.boost(target, traits=("protection_colors",)) if self.owner(target) == 0 else None)
                    else:
                        self.sygg_enter(p)

    def permanent_score(self, key):
        if key == "Emry, Lurker of the Loch":
            return 11
        return super().permanent_score(key)

    def use_utility(self):
        super().use_utility()
        for p in list(self.pieces(0)):
            n = self.permanent_name(p)
            if n == "Kwain, Itinerant Meddler" and self.tap_ability_ready(p) and len(self.hand) < 5:
                p.tapped = True
                self.draw(n)
                self.players[0].life += 1
                self.opponent_draws_all(1)
            if n == "Emry, Lurker of the Loch" and self.tap_ability_ready(p):
                opts = [k for k in self.graveyard if "Artifact" in spell_type(self.data[k]).split()
                        and self.can_pay(self.data[k].get("mana_cost", ""), card=k)]
                if opts:
                    k = max(opts, key=self.tutor_score)
                    p.tapped = True
                    self.graveyard.remove(k)
                    self.hand.append(k)
                    if self.cast_permanent(k):
                        self.resolve_gandalf_triggers()
                    else:
                        self.hand.remove(k)
                        self.graveyard.append(k)
            if n == "Ral, Monsoon Mage" and getattr(p, "face", 0) and self.phase == "main" and self.active == 0:
                flag = ("ral_loyalty", p.uid, self.players[0].turns)
                if flag not in self.turn_flags:
                    self.turn_flags.add(flag)
                    if p.loyalty >= 8 and len(self.hand) < 3:
                        p.loyalty -= 8
                        for _ in range(min(8, len(self.library))):
                            k = self.library.pop()
                            self.exile.append(k)
                            if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()):
                                self.playable_exile.append(k)
                                self.ral_free_exile.add(k)
                    elif p.loyalty >= 2 and (
                            (len(self.hand) < 3 and any(
                                "U" in self.permanent_data(q).get("colors", ()) for q in self.pieces(0) if q is not p))
                            or any(self.owner(q) and q.tough - q.damage <= 2
                                   and self.legal(q, "damage", 0) for q in self.units())):
                        p.loyalty -= 2
                        targets = [q for q in self.units() if self.owner(q)
                                   and q.tough - q.damage <= 2 and self.legal(q, "damage", 0)]
                        if targets:
                            q = max(targets, key=self.value)
                            amount = max(1, q.tough - q.damage)
                            self.deal_to_piece(q, amount, "Ral, Leyline Prodigy")
                            if amount < 2:
                                self.damage_opponent(2 - amount, "Ral, Leyline Prodigy")
                        else:
                            self.damage_opponent(2, "Ral, Leyline Prodigy")
                        if any("U" in self.permanent_data(q).get("colors", ())
                               for q in self.pieces(0) if q is not p):
                            self.draw("Ral, Leyline Prodigy")
                    else:
                        p.loyalty += 1
                        self.ral_discount += 1
                    self.note("loyalty", card=n, loyalty=p.loyalty)
            if n == "Minamo, School at Water's Edge" and not p.tapped and p.kind == "land":
                opts = [q for q in self.pieces(0) if q.tapped
                        and "Legendary" in self.permanent_data(q).get("type_line", "").split()
                        and self.tap_ability_ready(q) is False and q.kind == "unit"
                        and self.permanent_name(q) in ("Emry, Lurker of the Loch", "Kwain, Itinerant Meddler")]
                if opts:
                    p.tapped = True
                    if self.pay_cost("{U}"):
                        max(opts, key=lambda q: q.power).tapped = False
                    else:
                        p.tapped = False

    def intercept(self, i, why, targets):
        if i and why == "removal":
            for target in targets:
                if self.owner(target) != 0:
                    continue
                for source in self.pieces(0):
                    name = self.permanent_name(source)
                    if (name == "Sygg, River Guide" and self.has_type(target, "Merfolk")
                            and self.can_pay("{1}{W}")):
                        if self.pay_cost("{1}{W}"):
                            # The opposing source is abstract; choose a colour from its profile.
                            colors = getattr(self.players[i], "profile_colors", "U")
                            color = next(iter(colors), "U")
                            target.protection_color = color
                            self.note("protection", card=name, color=color, target=target.uid)
                            return True
                    if source is target and name == "Stenn, Paranoid Partisan" and self.can_pay("{1}{W}{U}"):
                        if self.pay_cost("{1}{W}{U}"):
                            self.remove(target, "exile", name, 0)
                            self.delayed_returns.append(name)
                            return True
        return super().intercept(i, why, targets)

    def legal(self, piece, mode, actor):
        color = getattr(piece, "protection_color", None)
        if self.owner(piece) != actor and color and actor in range(len(self.players)):
            if color in getattr(self.players[actor], "profile_colors", ""):
                return False
        return super().legal(piece, mode, actor)

    def can_block(self, attacker, blocker):
        if self.owner(attacker) == 0:
            if self.no_nonflying_blocks and "flying" not in blocker.traits:
                return False
            if self.permanent_name(attacker) == "Sygg, River Guide":
                defender = self.owner(blocker)
                if defender and "U" in getattr(self.players[defender], "profile_colors", ""):
                    return False
            if self.permanent_name(attacker) == "Sygg, Wanderwine Wisdom":
                return False
        return super().can_block(attacker, blocker)

    def opponent_draws(self, player, n):
        for _ in range(n):
            for p in self.pieces(0):
                if self.permanent_name(p) == "Niv-Mizzet, Parun":
                    self.pending_gandalf.append(Pending("Niv draw damage", self.niv_ping))
                if self.permanent_name(p) == "Smothering Tithe":
                    # Opponents can pay using their abstract mana resources.
                    if self.players[player].stock >= 2 and self.can_spend(player, 2):
                        self.spend(player, 2, "Smothering Tithe")
                    else:
                        self.queue_ability(p, "Smothering Tithe", self.put_treasure)

    def opponent_draws_all(self, n):
        for i in self.live():
            if i:
                self.opponent_draws(i, n)

    def start(self, i):
        if i == 0:
            self.ral_discount = 0
            for p in self.pieces(0):
                if hasattr(p, "protection_color"):
                    del p.protection_color
        result = super().start(i)
        if i and i in self.live():
            self.opponent_draws(i, 1)
            self.resolve_gandalf_triggers()
        return result

    def counter_development(self, i, kind):
        if self.silenced and i == 0:
            return False
        return super().counter_development(i, kind)

    def after_damage_step(self, i, hits, step, snapshot):
        if i != 0:
            return
        for p, opponent, damage in hits:
            if damage <= 0 or self.damage_prevented(opponent):
                continue
            for k in self.massimo_links.get(p.uid, []):
                if k in self.exile:
                    self.pending_gandalf.append(Pending("Massimo damage", lambda k=k: self.cast_permitted_copy(k)))
            for turn in self.sygg_draw.pop(p.uid, []):
                if turn == self.players[0].turns:
                    self.pending_gandalf.append(Pending("Sygg damage", lambda: self.draw("Sygg")))
            if self.surge_spell and self.surge_spell in self.exile:
                k = self.surge_spell
                self.pending_gandalf.append(Pending("Surge damage", lambda k=k: self.cast_permitted_copy(k)))
            for _ in range(self.heist_targets.count(opponent)):
                self.put_treasure().tapped = True
        self.resolve_gandalf_triggers()

    def cleanup_effects(self):
        super().cleanup_effects()
        self.silenced = False
        self.high_tides = 0
        self.no_nonflying_blocks = False
        self.restricted_mana.clear()
        self.heist_targets.clear()
        self.surge_spell = None
        self.sygg_draw.clear()
