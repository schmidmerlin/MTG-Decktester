"""Gandalf-specific pilot on the existing Lab table. No opponent or core changes."""
from collections import Counter
from .diagnostic import DiagnosticTable
from .rules import GANDALF, Pending, spell_face, spell_type
from .effects import GandalfEffects
from .activations import ActivatedAbilities
from .v1_cards import V1Cards
from .land_pilot import MODAL_LANDS


ADVENTURES = {"Gandalf, Goblins' Bane": ("Flameshape", 2),
              "Glamdring, Foe-hammer": ("Gleam of Death", 4)}


class GandalfPilotBase(ActivatedAbilities, GandalfEffects, DiagnosticTable):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for front, (back, value) in ADVENTURES.items():
            face = self.data[front]["card_faces"][1]
            self.data[back] = dict(face, cmc=value)
        self.adventure_exile = []
        self.flameshape_exile = []

    def cast_adventure(self, front, *, free=False):
        if front not in self.hand:
            return False
        back, _ = ADVENTURES[front]
        self.hand.remove(front)
        self.hand.append(back)
        ok = self.cast_from_hand(back, free=free, origin="adventure")
        if not ok:
            self.hand.remove(back)
            self.hand.append(front)
        return ok

    def resolve_gandalf(self):
        limit = 2 * self.wizard_count(legendary=True)
        legal = [k for k in self.hand
                 if {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())
                 and self.data[k]["cmc"] <= limit]
        adventures = {back: front for front, (back, value) in ADVENTURES.items()
                      if front in self.hand and value <= limit}
        chosen = self.choose_free_spell(legal + list(adventures), limit)
        self.note("gandalf_resolve", limit=limit, chosen=chosen)
        if hasattr(self, "record_gandalf_choice"):
            self.record_gandalf_choice(legal + list(adventures), chosen, limit)
        if chosen in adventures:
            self.cast_adventure(adventures[chosen], free=True)
        elif chosen is not None:
            self.cast_from_hand(chosen, free=True)

    def load_deck(self, main):
        from collections import Counter
        if len(main) != 99 or any(c > 1 and n not in ("Island", "Mountain", "Plains") for n, c in Counter(main).items()):
            raise ValueError("Expected 99 cards with singleton nonbasics")
        self.library = list(main)
        self.r.shuffle(self.library)
        self.fixture_library = self.library
        self.hand = []
        self.command = True
        self.command_casts = 0
        self.extra_turns = []
        self.extra_combats = 0
        self.turn_bonuses = {}
        self.used = set()
        self.delayed = []
        self.no_max_hand = False
        self.own_turn_number = 0
        self.land_dropped = False
        self.cast_this_turn = []
        self.playable_exile = []
        self.cast_log = []
        self.initialize_effects()
        # London mulligan, one free mulligan in multiplayer Commander.
        self.mulls = 0
        while True:
            hand = self.library[-7:]
            lands = sum(self.is_land_option(k) for k in hand)
            if 2 <= lands <= 4 or self.mulls >= 4:
                break
            self.mulls += 1
            self.r.shuffle(self.library)
        del self.library[-7:]
        self.hand = hand
        for _ in range(max(0, self.mulls - 1)):
            k = max(self.hand, key=lambda n: (self.is_land_option(n) and lands > 3,
                                              not self.is_land_option(n), self.data[n]["cmc"]))
            self.hand.remove(k)
            self.library.insert(0, k)
        for k in self.hand:
            self.note("access", card=k, source="opening")

    def note(self, event, **kw):
        if hasattr(self, "players"):
            kw.setdefault("own_turn", self.players[0].turns)
        return super().note(event, **kw)

    def is_land_option(self, key):
        return key in MODAL_LANDS or "Land" in spell_type(self.data[key]).split()

    def draw(self, source):
        if not self.library:
            self.players[0].alive = False
            self.note("eliminated", player=0, cause="empty_library")
            self.check()
            return
        key = self.library.pop()
        self.hand.append(key)
        self.note("access", card=key, source=source, source_kind="natural")
        self.draw_count += 1
        if self.draw_count == 2:
            for p in self.pieces(0):
                n = self.permanent_name(p)
                if n == "Alandra, Sky Dreamer":
                    self.queue_ability(p, n, lambda: self.make_token("Drake", 2, 2, ("flying",)))
                if n == "Minn, Wily Illusionist":
                    self.queue_ability(p, n, lambda: self.make_token("Illusion", 1, 1))
        if self.draw_count == 5:
            for p in self.pieces(0):
                if self.permanent_name(p) == "Alandra, Sky Dreamer":
                    self.queue_ability(p, "Alandra fifth draw", self.alandra_pump)
        self.sync_answers()
        for p in self.pieces(0):
            if self.permanent_name(p) == "Niv-Mizzet, Parun":
                self.pending_gandalf.append(Pending("Niv draw damage", self.niv_ping))

    def niv_ping(self):
        opponents = [i for i in self.live() if i]
        if opponents:
            self.players[min(opponents, key=lambda i: self.players[i].life)].life -= 1
            self.check()

    def remove(self, p, mode, cause, actor):
        owner = self.owner(p)
        name = self.permanent_name(p) if owner == 0 else ""
        original = self.labels.get(p.uid, "")
        commander = p.commander
        ok = super().remove(p, mode, cause, actor)
        if not ok or owner != 0:
            return ok
        if commander:
            self.command = True
        elif not p.token and original in self.data:
            if mode == "bounce":
                self.hand.append(original)
                self.note("access", card=original, source="bounce", source_kind="bounce")
            elif mode == "exile":
                self.exile.append(original)
            else:
                self.graveyard.append(original)
        self.on_departure(p, name, mode)
        self.refresh_stats()
        return ok

    def remove_many(self, events):
        return [self.remove(p, mode, cause, actor) for p, mode, cause, actor in events]

    def put(self, name, **kwargs):
        p = super().put(name, **kwargs)
        self.refresh_stats()
        return p

    def cast_permanent(self, key, *, command=False, free=False):
        if command:
            if key != GANDALF or not self.command:
                return False
        elif key not in self.hand and key not in self.playable_exile and key not in self.adventure_exile and key not in self.flameshape_exile:
            return False
        typ = spell_type(self.data[key])
        if "Land" in typ.split() or {"Instant", "Sorcery"} & set(typ.split()):
            return False
        cost = spell_face(self.data[key]).get("mana_cost", "")
        if not self.pay_cost(cost, free=free, tax=2*self.command_casts if command else 0, card=key):
            return False
        if command:
            self.command = False
            self.command_casts += 1
        else:
            if key in self.hand:
                self.hand.remove(key)
            elif key in self.adventure_exile:
                self.adventure_exile.remove(key)
                self.exile.remove(key)
            elif key in self.flameshape_exile:
                self.flameshape_exile.remove(key)
                self.exile.remove(key)
            else:
                self.playable_exile.remove(key)
                if key in self.exile:
                    self.exile.remove(key)
        self.cast_log.append(key)
        self.note("cast", card=key, free=free, cost=cost)
        uncounterable = getattr(self, "last_uncounterable", False)
        def resolve():
            if key != "Niv-Mizzet, Parun" and not uncounterable and self.counter_development(0, "commander" if command else "unit" if "Creature" in typ else "engine"):
                if command:
                    self.command = True
                else:
                    self.graveyard.append(key)
                self.note("resolution", card=key, success=False)
                return
            p = self.put(key, commander=command,
                         chosen_type="Wizard" if key in ("Roaming Throne", "Three Tree City") else None)
            self.note("permanent", card=key, id=p.uid)
            self.note("resolution", card=key, success=True)
            self.on_enter(p)
            self.refresh_stats()
        self.pending_gandalf.append(Pending(key, resolve, kind="spell", copyable=False))
        self.queue_all_cast_triggers(key)
        return True

    def cast_from_hand(self, key, *, free=False, x=0, origin=None):
        origin = origin or ("hand" if key in self.hand else "exile" if key in self.playable_exile
                            else "persistent_exile" if key in self.adventure_exile or key in self.flameshape_exile else "")
        zone = (self.hand if origin in ("hand", "copy", "rebound", "grave", "adventure")
                else self.adventure_exile if origin == "persistent_exile" and key in self.adventure_exile
                else self.flameshape_exile if origin == "persistent_exile" else self.playable_exile)
        if not origin or key not in zone:
            return False
        plan = self.plan_spell(key)
        if plan is None:
            return False
        if not free and "Sorcery" in spell_type(self.data[key]).split() and self.phase != "main":
            return False
        if free and x:
            raise ValueError("Free spell requires X=0")
        cost = spell_face(self.data[key]).get("mana_cost", "")
        reduction = self.spell_reduction(key)
        if len(self.cast_this_turn) == 1 and any(self.permanent_name(p) == "Alisaie Leveilleur" for p in self.pieces(0)):
            reduction += 2
        if key == "Blasphemous Act":
            reduction += len(self.units())
        plan = self.prepare_v1_plan(key, plan, free=free, cost=cost, reduction=reduction)
        if plan is None:
            return False
        additional = self.additional_v1_cost(key, plan)
        if key == "Mizzix's Mastery" and "overload" in plan.modes:
            cost = "{5}{R}{R}{R}"
        payment = ("" if free else cost) + additional
        if not self.pay_cost(payment, x=x, reduction=reduction, card=key):
            return False
        self.next_spell_reduction = 0
        zone.remove(key)
        if origin == "exile" and key in self.exile:
            self.exile.remove(key)
        if origin == "persistent_exile":
            self.exile.remove(key)
        if origin in ("hand", "adventure"):
            self.hand_casts.add(key)
        suspend_after = origin == "hand" and self.active != 0 and any(
            self.permanent_name(p) == "Gandalf of the Secret Fire" for p in self.pieces(0))
        if key == "Approach of the Second Sun" and origin == "hand":
            self.approach_cast_from_hand = getattr(self, "approach_seen", False)
            self.approach_seen = True
        if plan.discard:
            self.hand.remove(plan.discard)
            self.graveyard.append(plan.discard)
        self.cast_log.append(key)
        logged_key = next((f for f, (b, _) in ADVENTURES.items() if b == key), key)
        self.note("cast", card=logged_key, spell_name=key, free=free, cost=cost)
        def resolve():
            split = any(self.permanent_name(p) == "Samut, Tyrant of Naktamun" for p in self.pieces(0))
            success = split or not self.counter_development(0, "spell")
            if success:
                self.resolve_spell(key, plan)
            self.note("resolution", card=key, success=success)
            if origin == "copy":
                return
            if origin == "adventure":
                front = next(f for f, (back, _) in ADVENTURES.items() if back == key)
                if success:
                    self.exile.append(front)
                    self.adventure_exile.append(front)
                else:
                    self.graveyard.append(front)
                return
            if key == "Expropriate" and success:
                self.exile.append(key)
            elif suspend_after and success:
                self.exile.append(key)
                self.suspended.append([key, 3])
            elif key == "Improvisation Capstone" and success:
                self.exile.append(key)
                self.paradigm = True
            elif origin in ("grave", "adventure") or key == self.flashback_until_end:
                self.exile.append(key)
            elif key == "Approach of the Second Sun" and success and not self.approach_cast_from_hand:
                self.library.insert(max(0, len(self.library) - 6), key)
            elif key == "Nexus of Fate":
                self.library.append(key)
                self.r.shuffle(self.library)
            elif key in ("Recurring Insight", "World at War") and origin == "hand" and success:
                self.rebound.append(key)
            else:
                self.graveyard.append(key)
        spell = Pending(key, resolve, kind="spell", copyable=False)
        spell.spell_key, spell.spell_plan = key, plan
        self.pending_gandalf.append(spell)
        def offer_kitsa():
            for p in self.pieces(0):
                if self.permanent_name(p) == "Kitsa, Otterball Elite" and self.activate_kitsa_copy(p, spell):
                    break
        self.pending_gandalf.append(Pending("Pilot priority", offer_kitsa, copyable=False))
        self.queue_all_cast_triggers(key, plan)
        return True

    def play_main(self, *, land=True):
        if land and not self.land_dropped:
            options = [k for k in self.hand if self.is_land_option(k)]
            options += [k for k in self.flameshape_exile if self.wizard_count() and self.is_land_option(k)]
            if options:
                wanted = Counter(c for k in self.hand for c in spell_face(self.data[k]).get("mana_cost", "")
                                 if c in "WUR")
                def land_score(k):
                    from .mana import LAND_COLORS, FETCH
                    from .land_pilot import MODAL_COLORS
                    face = MODAL_LANDS.get(k, k)
                    colors = set(LAND_COLORS.get(face, MODAL_COLORS.get(face, "")))
                    if face in FETCH:
                        colors = set("WUR")
                    return sum(wanted[c] for c in colors) + (2 if face in FETCH else 0) - (3 if k in MODAL_LANDS else 0)
                k = max(options, key=lambda k: (land_score(k), k))
                from_hand = k in self.hand
                zone = self.hand if from_hand else self.flameshape_exile
                zone.remove(k)
                if self.play_land_face(k, pay_life=self.players[0].life > 12):
                    self.land_dropped = True
                    if not from_hand:
                        self.exile.remove(k)
                else:
                    zone.append(k)
        self.use_utility()
        for _ in range(60):
            if self.winner is not None or not self.players[0].alive:
                break
            if self.flashback_until_end in self.graveyard:
                k = self.flashback_until_end
                cost = spell_face(self.data[k]).get("mana_cost", "")
                if self.plan_spell(k) and self.can_pay(cost, card=k, reduction=self.spell_reduction(k)):
                    self.graveyard.remove(k)
                    self.hand.append(k)
                    if self.cast_from_hand(k, origin="grave"):
                        self.resolve_gandalf_triggers()
                        continue
                    self.hand.remove(k)
                    self.graveyard.append(k)
            defer = getattr(self, "defer_adventure", lambda k: False)
            if "Gandalf, Goblins' Bane" in self.hand and not defer("Gandalf, Goblins' Bane") and self.wizard_count() and self.can_pay("{1}{R}"):
                if self.cast_adventure("Gandalf, Goblins' Bane"):
                    self.resolve_gandalf_triggers()
                    continue
            if "Glamdring, Foe-hammer" in self.hand and not defer("Glamdring, Foe-hammer") and len(self.hand) < 4 and self.can_pay("{3}{U}"):
                if self.cast_adventure("Glamdring, Foe-hammer"):
                    self.resolve_gandalf_triggers()
                    continue
            choices = []
            extra = self.adventure_exile + (self.flameshape_exile if self.wizard_count() else [])
            for k in self.hand + self.playable_exile + extra + ([GANDALF] if self.command else []):
                if k in ADVENTURES and defer(k):
                    continue
                typ = spell_type(self.data[k])
                if "Land" in typ.split():
                    continue
                if {"Instant", "Sorcery"} & set(typ.split()):
                    plan = self.plan_spell(k)
                    if not plan or self.hold_spell(k):
                        continue
                    score = plan.score
                else:
                    score = self.permanent_score(k)
                cost = spell_face(self.data[k]).get("mana_cost", "")
                # Probe without changing the battlefield.
                reduction = self.spell_reduction(k) + (len(self.units()) if k == "Blasphemous Act" else 0)
                if not (k in getattr(self, "ral_free_exile", set()) and k in self.playable_exile) and not self.can_pay(cost, card=k, tax=2*self.command_casts if k == GANDALF else 0,
                                    reduction=reduction):
                    continue
                choices.append((score, k))
            if not choices:
                if self.try_accelerate():
                    continue
                break
            _, k = max(choices)
            if hasattr(self, "record_main_choice"):
                self.record_main_choice(choices, k)
            typ = spell_type(self.data[k])
            free_exile = k in getattr(self, "ral_free_exile", set()) and k in self.playable_exile
            ok = self.cast_from_hand(k, free=free_exile) if {"Instant", "Sorcery"} & set(typ.split()) else self.cast_permanent(k, command=k == GANDALF)
            if ok and free_exile:
                self.ral_free_exile.discard(k)
            if not ok:
                break
            self.resolve_gandalf_triggers()
            self.refresh_stats()
            self.sync_mana_count()
            self.use_utility()

    def can_pay(self, printed, *, card=None, tax=0, reduction=0):
        from .mana import casting_cost, payment_plan
        symbols, _ = casting_cost(printed, tax=tax, reduction=reduction)
        typ = spell_type(self.data[card]).split() if card else []
        def direct(symbols):
            return payment_plan(symbols, self.land_sources(), self.mana_pool,
                                legendary="Legendary" in typ, creature="Creature" in typ,
                                noncreature="Creature" not in typ,
                                subtype="Wizard" if "Wizard" in typ else "") is not None
        if direct(symbols):
            return True
        if card == "Harmonized Crescendo":
            _, rest = self.convoke_plan(printed)
            symbols, _ = casting_cost(rest, tax=tax, reduction=reduction)
            return direct(symbols)
        return False

    def pay_cost(self, printed, *, free=False, x=0, tax=0, reduction=0, card=None):
        if card == "Harmonized Crescendo" and not free:
            from .mana import casting_cost
            symbols, _ = casting_cost(printed, tax=tax, reduction=reduction)
            from .mana import payment_plan
            if payment_plan(symbols, self.land_sources(), self.mana_pool) is None:
                tapped, rest = self.convoke_plan(printed)
                for p in tapped:
                    p.tapped = True
                ok = super().pay_cost(rest, tax=tax, reduction=reduction, card=card)
                if not ok:
                    for p in tapped:
                        p.tapped = False
                else:
                    self.note("convoke", card=card, creatures=[p.uid for p in tapped])
                return ok
        return super().pay_cost(printed, free=free, x=x, tax=tax, reduction=reduction, card=card)

    def sync_mana_count(self):
        self.players[0].mana = len(self.mana_pool) + sum(max(map(len, s.outputs)) for s in self.land_sources()
                                                       if not s.restriction)

    def permanent_score(self, k):
        if k == GANDALF:
            return 13
        if k in ("Sol Ring", "Arcane Signet", "Izzet Signet", "Fellwar Stone",
                 "Talisman of Conviction", "Talisman of Creativity", "Talisman of Progress", "Relic of Legends"):
            return 12 if len(self.own_lands()) < 5 else 4
        if k in ("Archmage Emeritus", "Archmage of Runes", "Jeskai Ascendancy", "Veyran, Voice of Duality",
                 "Harmonic Prodigy", "Roaming Throne", "Storm-Kiln Artist"):
            return 10
        return 5 + int("Legendary" in spell_type(self.data[k]).split()) * 2

    def hold_spell(self, k):
        from .spell_policy import COUNTERS
        return k in COUNTERS or k == "Deflecting Swat"

    def own_turn(self):
        self.active = 0
        self.phase = "main"
        self.players[0].turns += 1
        for _ in range(getattr(self, "delayed_draws", 0)):
            self.draw("Arcane Denial")
        self.delayed_draws = 0
        self.mana_pool.extend("C" * getattr(self, "delayed_mana", 0))
        self.delayed_mana = 0
        self.own_turn_number += 1
        self.land_dropped = False
        self.cast_this_turn = []
        self.draw_count = 0
        self.hand_casts.clear()
        self.next_spell_reduction = 0
        self.used.clear()
        self.mana_pool.clear()
        for p in self.pieces(0):
            p.tapped = False
        self.draw("turn")
        self.resolve_gandalf_triggers()
        if not self.players[0].alive:
            return
        self.start_main_effects()
        if getattr(self, "paradigm", False):
            self.cast_permitted_copy("Improvisation Capstone")
        self.resolve_gandalf_triggers()
        for key in list(self.rebound):
            self.rebound.remove(key)
            if key not in self.exile:
                continue
            self.exile.remove(key)
            self.hand.append(key)
            if not self.cast_from_hand(key, free=True, origin="rebound"):
                self.hand.remove(key)
                self.exile.append(key)
        for item in list(self.suspended):
            item[1] -= 1
            if item[1] == 0:
                self.suspended.remove(item)
                key = item[0]
                if key in self.exile:
                    self.exile.remove(key)
                    self.hand.append(key)
                    self.cast_from_hand(key, free=True, origin="grave")
        self.resolve_gandalf_triggers()
        self.window = "precombat"
        self.play_main()
        self.mana_pool.clear()
        self.sync_mana_count()
        self.phase = "combat"
        if self.winner is None:
            self.combat(0)
        while self.extra_combats and self.winner is None:
            self.extra_combats -= 1
            for p in self.units(0):
                if getattr(p, "attacked_turn", False):
                    p.tapped = False
            self.combat(0)
        self.mana_pool.clear()
        self.sync_mana_count()
        self.phase = "main"
        if self.winner is None:
            self.window = "postcombat"
            self.play_main(land=False)
        self.phase = "end"
        self.end_copy_effects()
        self.cleanup_effects()
        self.mana_pool.clear()
        while len(self.hand) > 7 and not self.no_max_hand:
            k = min(self.hand, key=lambda n: (not self.is_land_option(n), -self.data[n]["cmc"]))
            self.hand.remove(k)
            self.graveyard.append(k)
        self.check()

    def before_combat(self, active):
        self.queue_gandalf_combat(active)
        if active == 0:
            for p in self.pieces(0):
                if self.permanent_name(p) == "Gogo, Master of Mimicry" and self.tap_ability_ready(p):
                    targets = [q for q in self.pending_gandalf if q.label == GANDALF and q.copyable]
                    if targets and self.hand and self.can_pay("{2}"):
                        if self.pay_cost("{2}"):
                            p.tapped = True
                            target = targets[-1]
                            self.pending_gandalf.append(Pending("Gogo activation",
                                lambda target=target: self.pending_gandalf.append(Pending(target.label, target.resolve)),
                                copyable=False))
        self.resolve_gandalf_triggers()
        self.refresh_stats()

    def after_attackers(self, active, attacks):
        if active == 0:
            for p, _ in attacks:
                p.attacked_turn = True
            self.attack_effects(attacks)
            self.resolve_gandalf_triggers()

    def finish(self):
        super().finish()
        self.sync_mana_count()

    def start(self, i):
        if i != 0:
            self.draw_count = 0
            self.cast_this_turn = []
            self.hand_casts.clear()
            self.mana_pool.clear()
            for p in self.pieces(0):
                if getattr(p, "attacked_turn", False):
                    p.attacked_turn = False
            self.sync_mana_count()
        self.sync_mana_count()
        return super().start(i)

    def sync_answers(self):
        from .spell_policy import COUNTERS, REMOVAL
        a = self.players[0].answers
        a.clear()
        a["counter"] = sum(k in COUNTERS for k in self.hand)
        a["remove"] = sum(k in REMOVAL or k == "Sink into Stupor" for k in self.hand)

    def sync_mana_count(self):
        from .mana import payment_plan
        self.players[0].mana = len(self.mana_pool) + len({s.key for s in self.land_sources()})
        self.sync_answers()

    def can_spend(self, i, cost):
        if i != 0:
            return super().can_spend(i, cost)
        return self.players[0].alive and self.can_pay("{%d}" % cost)

    def select_counter(self, why):
        from .spell_policy import COUNTERS
        for k in sorted((k for k in self.hand if k in COUNTERS),
                        key=lambda k: (self.data[k]["cmc"], k)):
            if k in ("An Offer You Can't Refuse", "Dovin's Veto") and why in ("unit", "commander"):
                continue
            if k == "Swan Song" and why in ("unit", "commander", "ramp", "part"):
                continue
            cost = spell_face(self.data[k]).get("mana_cost", "")
            if self.can_pay(cost, card=k, reduction=self.spell_reduction(k)):
                return k
        return None

    def counter_development(self, i, kind):
        previous = getattr(self, "counter_context", None)
        self.counter_context = (i, kind)
        try:
            return super().counter_development(i, kind)
        finally:
            self.counter_context = previous

    def answer(self, i, kind, why):
        if i:
            return super().answer(i, kind, why)
        if kind != "counter":
            return False
        if why not in ("unit", "commander"):
            for p in self.pieces(0):
                if self.permanent_name(p) == "Glen Elendra Archmage" and self.activate_glen(p, {"types": ["Instant"]}):
                    self.resolve_gandalf_triggers()
                    return True
        k = self.select_counter(why)
        if not k:
            return False
        cost = spell_face(self.data[k]).get("mana_cost", "")
        if not self.pay_cost(cost, card=k, reduction=self.spell_reduction(k)):
            return False
        self.hand.remove(k)
        self.cast_log.append(k)
        self.note("cast", card=k, free=False, cost=cost, reason="response:" + why)
        self.queue_all_cast_triggers(k)
        self.resolve_gandalf_triggers()
        self.graveyard.append(k)
        if k == "Arcane Denial":
            self.delayed_draws = getattr(self, "delayed_draws", 0) + 1
        if k in ("Mana Drain", "Mana Sculpt"):
            ctx = getattr(self, "counter_context", None)
            if ctx and ctx[0] is not None:
                if ctx[1] == "commander":
                    amount = self.commander_cost(ctx[0])
                else:
                    amount = next((e.get("cost", 0) for e in reversed(self.log)
                                   if e.get("event") == "mana" and e.get("player") == ctx[0]
                                   and e.get("reason") in ("unit", "engine", "spell", "ramp", "part", "stax")), 0)
                if k == "Mana Drain" or self.wizard_count():
                    self.delayed_mana = getattr(self, "delayed_mana", 0) + amount
        if k == "Swan Song":
            ctx = getattr(self, "counter_context", None)
            if ctx and ctx[0]:
                self.add(ctx[0], "unit", 2, 2, ("flying",), token=True)
        self.note("answer", player=0, kind=kind, reason=why, card=k)
        if any(self.permanent_name(p) == "Baral, Chief of Compliance" for p in self.pieces(0)):
            for p in self.pieces(0):
                if self.permanent_name(p) == "Baral, Chief of Compliance":
                    self.queue_ability(p, "Baral loot", self.loot_one)
            self.resolve_gandalf_triggers()
        self.sync_mana_count()
        return True

    def removal_spec(self, i):
        if i:
            return super().removal_spec(i)
        return ("creature", "exile")

    def removal_legal(self, i, p):
        if i:
            return super().removal_legal(i, p)
        from .spell_policy import REMOVAL
        return (self.owner(p) not in (None, 0) and p.kind == "unit"
                and self.legal(p, "exile", 0) and any(
                    k in REMOVAL and self.can_pay(spell_face(self.data[k]).get("mana_cost", ""),
                                                  card=k, reduction=self.spell_reduction(k))
                    for k in self.hand))

    def respond_remove(self, i, p, why):
        if i:
            return super().respond_remove(i, p, why)
        from .spell_policy import REMOVAL, Plan
        if not self.removal_legal(0, p):
            return False
        options = [k for k in self.hand if k in REMOVAL and self.can_pay(
            spell_face(self.data[k]).get("mana_cost", ""), card=k, reduction=self.spell_reduction(k))]
        k = min(options, key=lambda n: (self.data[n]["cmc"], n))
        cost = spell_face(self.data[k]).get("mana_cost", "")
        if not self.pay_cost(cost, card=k, reduction=self.spell_reduction(k)):
            return False
        self.hand.remove(k)
        self.cast_log.append(k)
        self.note("cast", card=k, free=False, cost=cost, reason="response:" + why)
        self.pending_gandalf.append(Pending(k, lambda: self.resolve_spell(
            k, Plan(k, targets=(p,))),
            kind="spell", copyable=False))
        self.queue_all_cast_triggers(k)
        self.resolve_gandalf_triggers()
        self.graveyard.append(k)
        self.sync_mana_count()
        return True

    def intercept(self, i, why, targets):
        if i and why == "removal":
            for p in targets:
                if self.owner(p) == 0 and self.protect_with_plaza(p):
                    return True  # The targeted spell or ability has lost its legal target.
        if i and why == "removal" and any(self.owner(p) == 0 for p in targets):
            key = "Deflecting Swat"
            if key in self.hand:
                mode = self.removal_spec(i)[1]
                choices = [p for p in self.units() if self.owner(p) != 0
                           and self.legal(p, mode, i)]
                commander = any(p.commander for p in self.units(0))
                if choices and self.pay_cost("{2}{R}", free=commander, card=key):
                    self.hand.remove(key)
                    self.cast_log.append(key)
                    self.note("cast", card=key, free=commander, cost="{2}{R}")
                    self.queue_all_cast_triggers(key)
                    self.resolve_gandalf_triggers()
                    self.graveyard.append(key)
                    p = max(choices, key=self.value)
                    self.remove(p, mode, key, i)
                    self.sync_mana_count()
                    return True
        return super().intercept(i, why, targets)


class GandalfPilot(V1Cards, GandalfPilotBase):
    """Active Legendary Aggro V1 pilot."""
