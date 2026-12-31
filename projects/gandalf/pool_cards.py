"""Additional card paths for the Gandalf exploration pilot."""
from .rules import spell_type, Pending
from .spell_policy import Plan

NEW_SPELLS = {"Brain Freeze", "Complete the Circuit", "Dragonstorm", "Enlightened Tutor",
              "Gamble", "Gifts Ungiven", "Helping Hand", "Intuition", "Storm of Souls",
              "Timetwister", "Wheel of Misfortune"}


class PoolCards:
    def resolve_gandalf_triggers(self):
        super().resolve_gandalf_triggers()
        if hasattr(self, "boosts"):
            self.refresh_stats()

    def land_sources(self):
        from .mana import Source
        sources = super().land_sources()
        for p in self.pieces(0):
            if self.permanent_name(p) == "Lotus Petal" and not p.tapped and not p.phased:
                sources.append(Source(p.uid, tuple("WURBG")))
        return sources

    def dream_pitch(self, printed, card, tax):
        if (not card or card not in self.hand or printed != self.data[card].get("mana_cost", "")
                or not any(self.permanent_name(p) == "Dream Halls" for p in self.pieces(0))):
            return None
        colors = set(self.data[card].get("colors", ()))
        opts = [k for k in self.hand if k != card and colors & set(self.data[k].get("colors", ()))]
        if not opts or tax and not super().can_pay("{%d}" % tax, card=card):
            return None
        return min(opts, key=self.discard_value)

    def can_pay(self, printed, *, card=None, tax=0, reduction=0):
        if self.dream_pitch(printed, card, tax) is not None:
            return True
        if card == "Complete the Circuit" and not super().can_pay(printed, card=card, tax=tax, reduction=reduction):
            _, rest = self.convoke_plan(printed)
            return super().can_pay(rest, card=card, tax=tax, reduction=reduction)
        return super().can_pay(printed, card=card, tax=tax, reduction=reduction)

    def pay_cost(self, printed, *, free=False, x=0, tax=0, reduction=0, card=None):
        petals = [p for p in self.pieces(0) if self.permanent_name(p) == "Lotus Petal" and not p.tapped]
        pitch = None
        if not free and not x and not super().can_pay(printed, card=card, tax=tax, reduction=reduction):
            pitch = self.dream_pitch(printed, card, tax)
        if pitch is not None:
            ok = self.pool_pay_cost("{%d}" % tax if tax else "", card=card)
            if ok:
                self.hand.remove(pitch)
                self.graveyard.append(pitch)
                self.note("alternative_cost", card=card, discarded=pitch)
        else:
            ok = self.pool_pay_cost(printed, free=free, x=x, tax=tax, reduction=reduction, card=card)
        if ok:
            for p in petals:
                if p.tapped:
                    self.remove(p, "sacrifice", "Lotus Petal", 0)
        return ok

    def pool_pay_cost(self, printed, *, free=False, x=0, tax=0, reduction=0, card=None):
        if card == "Complete the Circuit" and not free and not super().can_pay(
                printed, card=card, tax=tax, reduction=reduction):
            tapped, rest = self.convoke_plan(printed)
            for p in tapped:
                p.tapped = True
            ok = super().pay_cost(rest, x=x, tax=tax, reduction=reduction, card=card)
            if not ok:
                for p in tapped:
                    p.tapped = False
            return ok
        return super().pay_cost(printed, free=free, x=x, tax=tax, reduction=reduction, card=card)

    def cast_from_hand(self, key, **kwargs):
        start = len(self.pending_gandalf)
        ok = super().cast_from_hand(key, **kwargs)
        if ok and key in ("Storm of Souls", "Mnemonic Deluge"):
            spell = next((p for p in self.pending_gandalf[start:] if p.label == key and p.kind == "spell"), None)
            if spell:
                resolve = spell.resolve
                def exile_after():
                    resolve()
                    if key in self.graveyard:
                        self.graveyard.remove(key)
                        self.exile.append(key)
                spell.resolve = exile_after
        return ok

    def plan_spell(self, key, stack_spell=None):
        if key == "Boros Charm":
            if self.phase == "combat" and self.units(0):
                p = max(self.units(0), key=lambda p: p.power)
                return Plan(key, modes=("double",), targets=(p,), score=6)
            return Plan(key, modes=("damage",), score=4)
        if key not in NEW_SPELLS:
            return super().plan_spell(key, stack_spell)
        if key == "Complete the Circuit":
            return Plan(key, score=7) if any(
                {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split())
                for k in self.hand if k != key) else None
        if key == "Enlightened Tutor":
            return Plan(key, score=5) if any(
                {"Artifact", "Enchantment"} & set(spell_type(self.data[k]).split())
                for k in self.library) else None
        if key in ("Gamble", "Intuition", "Gifts Ungiven"):
            return Plan(key, score=6) if self.library else None
        if key == "Helping Hand":
            options = [k for k in self.graveyard if "Creature" in spell_type(self.data[k]).split()
                       and self.data[k]["cmc"] <= 3]
            return Plan(key, targets=(max(options, key=self.tutor_score),), score=5) if options else None
        if key == "Storm of Souls":
            options = [k for k in self.graveyard if "Creature" in spell_type(self.data[k]).split()]
            return Plan(key, score=len(options)*2) if options else None
        if key == "Dragonstorm":
            return Plan(key, score=7) if any("Dragon" in self.data[k]["type_line"].split() for k in self.library) else None
        if key == "Brain Freeze":
            return Plan(key, score=1) if any(i for i in self.live()) else None
        if key in ("Timetwister", "Wheel of Misfortune"):
            return Plan(key, score=4+max(0, 4-len(self.hand)))
        return None

    def resolve_spell(self, key, plan):
        if key == "Boros Charm":
            if "double" in plan.modes and plan.targets and self.owner(plan.targets[0]) is not None:
                self.boost(plan.targets[0], traits=("double",))
            elif "indestructible" in plan.modes:
                for p in self.pieces(0):
                    if p.kind != "land":
                        self.boost(p, traits=("indestructible",))
            else:
                self.damage_opponent(4, key)
            return
        if key not in NEW_SPELLS:
            return super().resolve_spell(key, plan)
        if key == "Enlightened Tutor":
            self.tutor(lambda k: bool({"Artifact", "Enchantment"} & set(spell_type(self.data[k]).split())), "top")
        elif key == "Gamble":
            self.tutor(lambda k: True, "hand")
            if self.hand:
                k = self.r.choice(self.hand)
                self.hand.remove(k)
                self.graveyard.append(k)
        elif key in ("Intuition", "Gifts Ungiven"):
            size = 3 if key == "Intuition" else 4
            options = sorted(set(self.library), key=lambda k: (self.tutor_score(k), k), reverse=True)[:size]
            for k in options:
                self.library.remove(k)
            self.r.shuffle(self.library)
            # The opponent chooses the least valuable cards for the hand.
            hand_count = 1 if key == "Intuition" else max(0, len(options)-2)
            for i, k in enumerate(reversed(options)):
                if i < hand_count:
                    self.hand.append(k)
                    self.note("access", card=k, source=key, source_kind="tutor")
                else:
                    self.graveyard.append(k)
        elif key == "Helping Hand":
            k = plan.targets[0]
            if k in self.graveyard and "Creature" in spell_type(self.data[k]).split() and self.data[k]["cmc"] <= 3:
                self.graveyard.remove(k)
                p = self.put(k)
                p.tapped = True
                self.on_enter(p)
        elif key == "Timetwister":
            self.library.extend(self.hand)
            self.library.extend(self.graveyard)
            self.hand.clear()
            self.graveyard.clear()
            self.r.shuffle(self.library)
            self.draw_n(7, key)
            for i in self.live():
                if i:
                    self.players[i].stock = 7
        elif key == "Wheel of Misfortune":
            # Opponent choices are a model assumption, recorded for review.
            chosen = 7 if len(self.hand) < 5 else 0
            bids = [chosen] + [min(9, max(0, self.players[i].stock)) for i in self.live() if i]
            if chosen == max(bids):
                self.players[0].life -= chosen
            for i, bid in zip((i for i in self.live() if i), bids[1:]):
                if bid == max(bids):
                    self.players[i].life -= bid
                if bid != min(bids):
                    self.players[i].stock = 7
            if chosen != min(bids):
                self.discard_n(len(self.hand))
                self.draw_n(7, key)
            self.note("wheel_bids", card=key, bids=bids)
            self.check()
        elif key == "Storm of Souls":
            creatures = [k for k in self.graveyard if "Creature" in spell_type(self.data[k]).split()]
            for k in creatures:
                self.graveyard.remove(k)
                p = self.put(k)
                p.pool_spirit = True
                p.extra_types = ("Spirit",)
                p.base_traits = tuple(set(p.base_traits) | {"flying"})
                self.on_enter(p)
            self.refresh_stats()
        elif key == "Dragonstorm":
            opts = [k for k in self.library if "Dragon" in self.data[k]["type_line"].split()]
            if opts:
                k = max(opts, key=self.tutor_score)
                self.library.remove(k)
                p = self.put(k)
                self.on_enter(p)
            self.r.shuffle(self.library)
        elif key == "Brain Freeze":
            self.opponent_library = getattr(self, "opponent_library", {i: 90 for i in range(1, 4)})
            foes = [i for i in self.live() if i]
            if foes:
                target = min(foes, key=lambda i: self.opponent_library[i])
                actual = min(3, self.opponent_library[target])
                self.opponent_library[target] -= actual
                self.note("mill", card=key, player=target, amount=actual)
        elif key == "Complete the Circuit":
            self.pool_circuit = True
        self.refresh_stats()
        self.check()

    def queue_all_cast_triggers(self, key, plan=None):
        prior = len(self.cast_this_turn)
        start = len(self.pending_gandalf)
        super().queue_all_cast_triggers(key, plan)
        for trigger in self.pending_gandalf[start:]:
            if trigger.label == "Kykar, Zephyr Awakener":
                options = [p for p in self.units(0) if self.permanent_name(p) in
                           ("Spellseeker", "Emry, Lurker of the Loch", "Massimo, the Magician")]
                target = max(options, key=lambda p: p.power) if options else None
                def kykar(target=target):
                    if target is not None and self.owner(target) == 0:
                        name = self.permanent_name(target)
                        self.remove(target, "exile", "Kykar blink", 0)
                        self.delayed_returns.append(name)
                    else:
                        self.make_token("Spirit", 1, 1, ("flying",))
                trigger.resolve = kykar
        if key in ("Brain Freeze", "Dragonstorm") and prior and plan:
            self.pending_gandalf.append(Pending("Storm", lambda: self.copy_fixture_spell(key, plan, prior)))
        if getattr(self, "pool_circuit", False) and {"Instant", "Sorcery"} & set(spell_type(self.data[key]).split()):
            self.pool_circuit = False
            if plan:
                self.pending_gandalf.append(Pending("Complete the Circuit", lambda: self.copy_fixture_spell(key, plan, 2)))

    def refresh_stats(self):
        super().refresh_stats()
        for p in self.units(0):
            if getattr(p, "pool_spirit", False):
                counters = getattr(p, "plus_counters", 0) - getattr(p, "minus_counters", 0)
                boost = self.boosts.get(p.uid, (0, 0, ()))
                p.power, p.tough = 1+counters+boost[0], 1+counters+boost[1]
            if getattr(p, "pool_indestructible_until", 0) > self.players[0].turns:
                p.traits = tuple(set(p.traits) | {"indestructible"})

    def cleanup_effects(self):
        super().cleanup_effects()
        self.pool_circuit = False

    def pool_counter_payment(self, key):
        if key not in self.hand:
            return None
        commander = any(p.commander for p in self.pieces(0))
        if key == "Fierce Guardianship" and commander:
            return "free", None
        if key == "Force of Will" and self.players[0].life > 1:
            blue = [k for k in self.hand if k != key and "U" in self.data[k].get("colors", ())]
            if blue:
                return "pitch", min(blue, key=self.discard_value)
        cost = self.data[key]["mana_cost"]
        if self.can_pay(cost, card=key, reduction=self.spell_reduction(key)):
            return "mana", None
        return None

    def sync_answers(self):
        super().sync_answers()
        self.players[0].answers["counter"] += sum(
            k in ("Fierce Guardianship", "Force of Will") and self.pool_counter_payment(k) is not None
            for k in self.hand)

    def hold_spell(self, key):
        return key in ("Fierce Guardianship", "Force of Will") or super().hold_spell(key)

    def answer(self, i, kind, why):
        if i != 0 or kind != "counter" or why in ("unit", "commander"):
            return super().answer(i, kind, why)
        choices = [(k, self.pool_counter_payment(k)) for k in self.hand
                   if k in ("Fierce Guardianship", "Force of Will")]
        choices = [(k, p) for k,p in choices if p]
        if not choices:
            return super().answer(i, kind, why)
        k, (mode, pitch) = min(choices, key=lambda pair: (pair[1][0] == "mana", pair[0]))
        if mode == "mana" and not self.pay_cost(self.data[k]["mana_cost"], card=k, reduction=self.spell_reduction(k)):
            return False
        self.hand.remove(k)
        if mode == "pitch":
            self.hand.remove(pitch)
            self.exile.append(pitch)
            self.players[0].life -= 1
        self.cast_log.append(k)
        self.note("cast", card=k, free=mode != "mana", reason="response:" + why)
        self.queue_all_cast_triggers(k)
        self.resolve_gandalf_triggers()
        self.graveyard.append(k)
        for p in self.pieces(0):
            if self.permanent_name(p) == "Baral, Chief of Compliance":
                self.queue_ability(p, "Baral loot", self.loot_one)
        self.resolve_gandalf_triggers()
        self.note("answer", player=0, kind=kind, reason=why, card=k)
        self.sync_mana_count()
        return True

    def cast_permanent(self, key, **kwargs):
        if key != "Curiosity":
            return super().cast_permanent(key, **kwargs)
        targets = [p for p in self.units(0) if self.legal(p, "aura", 0)]
        if not targets:
            return False
        target = max(targets, key=lambda p: (
            self.permanent_name(p) in ("Niv-Mizzet, the Firemind", "Niv-Mizzet, Parun"), p.power))
        start = len(self.pending_gandalf)
        ok = super().cast_permanent(key, **kwargs)
        if ok:
            spell = next(p for p in self.pending_gandalf[start:] if p.label == key and p.kind == "spell")
            resolve = spell.resolve
            def attach():
                if self.owner(target) is None or not self.legal(target, "aura", 0):
                    self.graveyard.append(key)
                    return
                resolve()
                aura = next((p for p in self.pieces(0) if self.permanent_name(p) == key), None)
                if aura:
                    aura.attached_to = target.uid
            spell.resolve = attach
        return ok

    def draw(self, source):
        before = self.draw_count
        super().draw(source)
        if self.draw_count > before:
            for p in self.pieces(0):
                if self.permanent_name(p) == "Niv-Mizzet, the Firemind":
                    self.queue_ability(p, "Firemind damage", lambda p=p: self.pool_niv_damage(p))

    def pool_niv_damage(self, p):
        opponents = [i for i in self.live() if i]
        if opponents:
            i = min(opponents, key=lambda i: self.players[i].life)
            self.players[i].life -= 1
            self.note("spell_damage", card=self.permanent_name(p), player=i, amount=1)
            self.pool_damage_triggers(p.uid, i, 1, noncombat=True)
            self.check()

    def pool_damage_triggers(self, source_uid, opponent, amount, *, noncombat):
        if amount <= 0 or self.damage_prevented(opponent):
            return
        for p in self.pieces(0):
            name = self.permanent_name(p)
            if name == "Curiosity" and getattr(p, "attached_to", None) == source_uid:
                self.queue_ability(p, "Curiosity draw", lambda: self.draw("Curiosity"))
            if name == "Niv-Mizzet, Visionary" and noncombat:
                self.queue_ability(p, "Visionary draw", lambda amount=amount: self.draw_n(amount, "Visionary"))

    def after_damage_step(self, i, hits, step, snapshot):
        super().after_damage_step(i, hits, step, snapshot)
        if i == 0:
            for p, opponent, damage in hits:
                self.pool_damage_triggers(p.uid, opponent, damage, noncombat=False)
            self.resolve_gandalf_triggers()

    def remove(self, p, mode, cause, actor):
        visionary = self.permanent_name(p) == "Niv-Mizzet, Visionary" and self.owner(p) == 0
        attached = [q for q in self.pieces(0) if getattr(q, "attached_to", None) == p.uid
                    and self.permanent_name(q) == "Curiosity"]
        ok = super().remove(p, mode, cause, actor)
        if ok:
            if visionary and not any(self.permanent_name(q) == "Niv-Mizzet, Visionary" for q in self.pieces(0)):
                self.no_max_hand = getattr(self, "pool_visionary_previous", False)
            for aura in attached:
                if self.owner(aura) == 0:
                    self.remove(aura, "sacrifice", "unattached aura", 0)
        return ok

    def niv_ping(self):
        foes = [i for i in self.live() if i]
        sources = [p for p in self.pieces(0) if self.permanent_name(p) == "Niv-Mizzet, Parun"]
        if foes and sources:
            i = min(foes, key=lambda i: self.players[i].life)
            self.pool_damage_triggers(sources[0].uid, i, 1, noncombat=True)
        return super().niv_ping()

    def damage_opponent(self, amount, source):
        foes = [i for i in self.live() if i]
        if foes and amount > 0:
            i = min(foes, key=lambda i: self.players[i].life)
            pieces = [p for p in self.pieces(0) if self.permanent_name(p) == source]
            self.pool_damage_triggers(pieces[0].uid if pieces else None, i, amount, noncombat=True)
        return super().damage_opponent(amount, source)

    def on_enter(self, p):
        super().on_enter(p)
        name = self.permanent_name(p)
        if name == "Narset, Parter of Veils":
            p.loyalty = 5
        if name == "Niv-Mizzet, Visionary":
            self.pool_visionary_previous = self.no_max_hand
            self.no_max_hand = True

    def activate_pool_narset(self, p):
        key = ("narset", p.uid)
        if (self.permanent_name(p) != "Narset, Parter of Veils" or self.owner(p) != 0
                or self.phase != "main" or self.active != 0 or key in self.turn_flags
                or getattr(p, "loyalty", 0) < 2):
            return False
        p.loyalty -= 2
        self.turn_flags.add(key)
        def resolve():
            top = [self.library.pop() for _ in range(min(4, len(self.library)))]
            opts = [k for k in top if not {"Creature", "Land"} & set(spell_type(self.data[k]).split())]
            if opts:
                k = max(opts, key=self.tutor_score)
                top.remove(k)
                self.hand.append(k)
                self.note("access", card=k, source="Narset", source_kind="selection")
            self.r.shuffle(top)
            self.library[0:0] = top
        self.pending_gandalf.append(Pending("Narset -2", resolve))
        return True

    def use_utility(self):
        super().use_utility()
        for p in list(self.pieces(0)):
            if self.permanent_name(p) == "Niv-Mizzet, the Firemind" and self.tap_ability_ready(p):
                if len(self.hand) < 5:
                    p.tapped = True
                    self.pending_gandalf.append(Pending("Firemind draw", lambda: self.draw("Firemind")))
                    self.resolve_gandalf_triggers()
            if self.permanent_name(p) == "Narset, Parter of Veils" and self.activate_pool_narset(p):
                self.resolve_gandalf_triggers()

    def play_main(self, *, land=True):
        super().play_main(land=land)
        for _ in range(20):
            if self.winner is not None or not any(self.permanent_name(p) == "Underworld Breach"
                                                  for p in self.pieces(0)):
                break
            options = []
            for k in self.graveyard:
                typ = set(spell_type(self.data[k]).split())
                if "Land" in typ or len(self.graveyard) < 4:
                    continue
                if typ & {"Instant", "Sorcery"}:
                    plan = self.plan_spell(k)
                    if not plan or plan.score <= 0 or self.hold_spell(k):
                        continue
                    score = plan.score
                else:
                    score = self.permanent_score(k)
                if self.can_pay(self.data[k].get("mana_cost", ""), card=k, reduction=self.spell_reduction(k)):
                    options.append((score, k))
            if not options:
                break
            _, k = max(options)
            others = sorted((n for n in self.graveyard if n != k), key=self.discard_value, reverse=True)[:3]
            self.graveyard.remove(k)
            for n in others:
                self.graveyard.remove(n)
                self.exile.append(n)
            self.hand.append(k)
            typ = set(spell_type(self.data[k]).split())
            ok = self.cast_from_hand(k) if typ & {"Instant", "Sorcery"} else self.cast_permanent(k)
            if not ok:
                self.hand.remove(k)
                self.graveyard.append(k)
                for n in others:
                    self.exile.remove(n)
                    self.graveyard.append(n)
                break
            self.hand_casts.discard(k)
            self.note("escape", card=k, exiled=others)
            self.resolve_gandalf_triggers()
            super().play_main(land=False)

    def cleanup_effects(self):
        for p in list(self.pieces(0)):
            if self.permanent_name(p) == "Underworld Breach":
                self.remove(p, "sacrifice", "Underworld Breach", 0)
        super().cleanup_effects()

    def before_combat(self, active):
        if active == 0:
            for p in self.pieces(0):
                if self.permanent_name(p) == "Venat, Heart of Hydaelyn" and getattr(p, "face", 0):
                    options = [q for q in self.units(0) if q is not p and self.legal(q, "target", 0)]
                    if options:
                        target = max(options, key=lambda q: (self.is_legendary_wizard(q), q.power))
                        def blessing(target=target):
                            if self.owner(target) == 0 and self.legal(target, "target", 0):
                                target.plus_counters = getattr(target, "plus_counters", 0) + 1
                                target.pool_indestructible_until = self.players[0].turns + 1
                                if "Legendary" in self.permanent_data(target).get("type_line", "").split():
                                    self.draw("Hydaelyn")
                        self.queue_ability(p, "Blessing of Light", blessing)
        return super().before_combat(active)

    def opponent_draws(self, player, n):
        if any(self.permanent_name(p) == "Narset, Parter of Veils" for p in self.pieces(0)):
            counts = getattr(self, "pool_opp_draw_counts", {})
            n = min(n, max(0, 1-counts.get(player, 0)))
        else:
            counts = getattr(self, "pool_opp_draw_counts", {})
        counts[player] = counts.get(player, 0) + n
        self.pool_opp_draw_counts = counts
        return super().opponent_draws(player, n)

    def start(self, i):
        self.pool_opp_draw_counts = {}
        before = self.players[i].stock
        extra = sum(p.kind == "engine" for p in self.pieces(i)) if i and any(
            self.permanent_name(p) == "Narset, Parter of Veils" for p in self.pieces(0)) else 0
        result = super().start(i)
        if extra:
            self.players[i].stock = max(0, self.players[i].stock-extra)
        return result

    def own_turn(self):
        self.pool_opp_draw_counts = {}
        return super().own_turn()
