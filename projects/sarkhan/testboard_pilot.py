"""Deck-local pilot extensions for the Sarkhan testboard."""
import json
from .audit import HERE
from .pilot import SarkhanPilot
from .rules import COMMANDER
from projects.gandalf.mana import payment_plan

EXTRA = json.loads((HERE / "testboard_oracle.json").read_text())
CURRENT = json.loads((HERE / "current_cards_oracle.json").read_text())
FABLE = "Fable of the Mirror-Breaker"
REFLECTION = "Reflection of Kiki-Jiki"
STORM = "Stormscale Scion"
SPELLS = {"Chain Reaction", "Raise the Palisade", "Will of the Temur", "Call Forth the Tempest"}

class TestboardPilot(SarkhanPilot):
    extra_spells = SPELLS
    marang_corrected = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.data.update(EXTRA)
        self.data.update(CURRENT)
        self.data[REFLECTION] = dict(EXTRA[FABLE]["card_faces"][1], cmc=3,
                                     color_identity=["R"], colors=["R"])
        self.spells_this_turn = 0
        self.turn_casts = []
        self.free_cast = False
        self.test_pumps = []
        self.end_tokens = []
        self.test_sagas = []
        self.test_board_ready = True
        self.drain_mana_pending = []

    def put(self, name, **kwargs):
        piece = super().put(name, **kwargs)
        if name == "Sarkhan, Fireblood":
            piece.loyalty = 3
        return piece

    def sources(self):
        from projects.gandalf.mana import Source
        result = super().sources()
        for p in self.pieces(0):
            if not p.tapped and self.labels.get(p.uid) == "Lapis Orb of Dragonkind":
                result.append(Source(p.uid, ("U",)))
        return result

    def refresh_continuous(self):
        super().refresh_continuous()
        units = self.units(0)
        names = self.names()
        mountains = sum("Mountain" in getattr(q, "subtypes", ()) for q in self.pieces(0) if q.kind == "land")
        for p in units:
            bonus = (3 * names.count("Crucible of Fire") * int(self.is_dragon(p))
                     + (names.count(STORM) - int(self.dragon_name(p) == STORM)) * int(self.is_dragon(p))
                     + 2 * mountains * int(self.dragon_name(p) == "Desert Were-Worm")
                     + 2 * int(self.dragon_name(p) == "Tyrant's Familiar" and
                               any(q.commander for q in self.pieces(0))))
            old = getattr(p, "test_bonus", 0)
            p.power += bonus - old
            p.tough += bonus - old
            p.test_bonus = bonus
            if self.dragon_name(p) == "Tyrant's Familiar":
                p.lieutenant = any(q.commander for q in self.pieces(0))

    def offering_choice(self, n, tax=0):
        import re
        if n != "Blast-Furnace Hellkite":
            return None
        choices = []
        for p in self.pieces(0):
            if "artifact" not in p.card_types:
                continue
            name = self.labels.get(p.uid)
            cost = self.data.get(name, {}).get("mana_cost", "")
            if not cost:
                continue
            symbols = re.findall(r"\{([^}]+)\}", cost)
            if any(not (v.isdigit() or v in "WUBRGC") for v in symbols):
                continue
            generic = max(0, 7 + tax - sum(int(v) for v in symbols if v.isdigit()))
            colored = ["R", "R"]
            for v in symbols:
                if v.isdigit():
                    continue
                if v in colored:
                    colored.remove(v)
                else:
                    generic = max(0, generic - 1)
            alternate = ("{%d}" % generic if generic else "") + "".join("{%s}" % v for v in colored)
            plan = super().payment(n, alternate=alternate)
            if plan is not None:
                choices.append((len(plan[0]), self.value(p), p.uid, p, alternate, plan))
        return min(choices, key=lambda v: v[:3]) if choices else None

    def payment(self, n, tax=0, x=0, alternate=None):
        if self.free_cast:
            return ([], list(self.mana_pool))
        if n == "Blast-Furnace Hellkite" and alternate is None:
            choice = self.offering_choice(n, tax)
            if choice is not None:
                return choice[-1]
        return super().payment(n, tax, x, alternate)

    def pay_card(self, n, tax=0, x=0, alternate=None):
        if self.free_cast:
            if n == "Seize the Spoils":
                self.discard_one(n, exclude=(n,))
            return True
        choice = self.offering_choice(n, tax) if n == "Blast-Furnace Hellkite" and alternate is None else None
        if choice:
            _, _, _, artifact, cost, _ = choice
            ok = super().pay_card(n, alternate=cost)
            if ok:
                self.remove(artifact, "sacrifice", "artifact offering", 0)
            return ok
        before = {p.uid: p.tapped for p in self.pieces(0)}
        ok = super().pay_card(n, tax, x, alternate)
        if ok and n == "Seize the Spoils":
            self.discard_one(n, exclude=(n,))
        if ok and "Dragon" in self.data[n]["type_line"].split() and "Creature" in self.data[n]["type_line"].split():
            for p in self.pieces(0):
                if self.labels.get(p.uid) == "Lapis Orb of Dragonkind" and p.tapped and not before.get(p.uid):
                    self.scry_two()
        return ok

    def scry_two(self):
        top = [self.library.pop() for _ in range(min(2, len(self.library)))]
        top.sort(key=lambda n: (self.land_option(n) and self.players[0].lands < 5,
                                n in {"Rhystic Study", "Mystic Remora", "Sol Ring"},
                                -self.data[n]["cmc"]), reverse=True)
        if top and self.data[top[0]]["cmc"] >= 7 and self.players[0].lands < 5:
            self.library.insert(0, top.pop(0))
        self.library.extend(reversed(top))
        self.note("scry", source="Lapis Orb of Dragonkind", amount=len(top))

    def draw(self, source):
        super().draw(source)
        if source == "turn":
            self.advance_sagas()
            self.release_drain_mana()

    def discard_one(self, source, exclude=()):
        options = [n for n in self.hand if n not in exclude]
        if not options:
            return False
        n = max(options, key=lambda k: (self.land_option(k) and self.players[0].lands >= 5,
                                        self.data[k]["cmc"], k))
        self.hand.remove(n)
        self.graveyard.append(n)
        self.note("discard", card=n, source=source)
        return True

    def advance_sagas(self):
        for p in list(self.pieces(0)):
            n = self.dragon_name(p)
            if n in {FABLE, "Summon: Bahamut"} and not getattr(p, "transformed", False):
                p.chapter = getattr(p, "chapter", 1) + 1
                self.chapter_effect(p, n, p.chapter)

    def chapter_effect(self, p, n, chapter):
        self.note("chapter", card=n, chapter=chapter)
        if n == FABLE:
            if chapter == 1:
                q = self.add(0, "unit", 2, 2, token=True)
                self.labels[q.uid] = "@GoblinShaman"
                q.subtypes = frozenset({"Goblin", "Shaman"})
                self.dragon_entered(q)
                self.resolve_dragon_events()
            elif chapter == 2:
                count = 0
                while count < 2 and len(self.hand) > 2 and self.discard_one(n):
                    count += 1
                for _ in range(count):
                    self.draw(n)
            elif chapter == 3:
                self.remove(p, "exile", "transform", 0)
                if FABLE in self.exile:
                    self.exile.remove(FABLE)
                q = self.put(REFLECTION)
                q.transformed = True
                self.permanent_effects(q, REFLECTION)
        elif n == "Summon: Bahamut":
            if chapter in (1, 2):
                self.destroy_best_nonland()
            elif chapter == 3:
                self.draw(n)
                self.draw(n)
            elif chapter == 4:
                amount = sum(self.data.get(self.labels.get(q.uid), {}).get("cmc", 0)
                             for q in self.pieces(0) if q is not p and q.kind != "land")
                for i in list(self.live()):
                    if i:
                        self.deal(p, i, amount)
            if chapter == 4 and self.owner(p) == 0:
                self.remove(p, "sacrifice", "saga", 0)

    def destroy_best_nonland(self):
        choices = [p for p in self.pieces() if self.owner(p) != 0 and p.kind != "land"
                   and self.legal(p, "destroy", 0)]
        if choices:
            self.remove(max(choices, key=self.value), "destroy", "testboard", 0)

    def permanent_effects(self, p, n):
        if n == "Sarkhan, Fireblood":
            p.loyalty = 3
        if n in {FABLE, "Summon: Bahamut"}:
            p.chapter = 1
            self.chapter_effect(p, n, 1)
        if n == "Dragonologist":
            top = [self.library.pop() for _ in range(min(6, len(self.library)))]
            eligible = [k for k in top if set(self.data[k]["type_line"].replace("—", " ").split())
                        & {"Instant", "Sorcery", "Dragon"}]
            if eligible:
                k = max(eligible, key=lambda k: self.data[k]["cmc"])
                top.remove(k)
                self.hand.append(k)
                self.note("tutor_draw", card=k, tutor=n)
            self.r.shuffle(top)
            self.library[0:0] = top
        if n == "Roiling Dragonstorm":
            self.draw(n)
            self.draw(n)
            self.discard_one(n)
        if n == "Magmatic Hellkite":
            # The Lab has no individual opponent land cards. Model a multicolour
            # opponent as having a nonbasic, replaced by a tapped basic.
            import random
            foes = [i for i in self.live() if i and self.players[i].lands >= 2
                    and random.Random(f"{self.seed}:nonbasic:{p.uid}:{i}").random() < .6]
            if foes:
                i = max(foes, key=self.danger)
                self.note("nonbasic_replaced", player=i, stun=1, source=n)
                self.test_stun = getattr(self, "test_stun", {})
                self.test_stun[i] = self.test_stun.get(i, 0) + 1
                self.players[i].mana = max(0, self.players[i].mana - 1)
        if n == "Knollspine Dragon":
            foes = [i for i in self.live() if i]
            if foes:
                i = max(foes, key=lambda j: self.damage_dealt(j))
                amount = self.damage_dealt(i)
                if amount > len(self.hand):
                    while self.discard_one(n):
                        pass
                    for _ in range(amount):
                        self.draw(n)
        if n == "Hraesvelgr of the First Brood":
            self.shiva()
        super().permanent_effects(p, n)

    def damage_dealt(self, i):
        return max(0, getattr(self, "_start_life", {}).get(i, 40) - self.players[i].life)

    def shiva(self):
        options = self.units(0)
        if options:
            p = max(options, key=lambda q: q.power)
            p.power += 1
            p.traits = tuple(set(p.traits) | {"unblockable"})
            self.test_pumps.append(p)

    def cast_card(self, n, command=False, x=0, overload=False):
        if n == "Seize the Spoils" and not any(k != n for k in self.hand):
            return False
        previous = self.spells_this_turn
        noncreature = "Creature" not in self.data[n]["type_line"].split(" // ")[0].split()
        shivas = sum(self.dragon_name(p) == "Hraesvelgr of the First Brood" for p in self.pieces(0))
        self.spells_this_turn += 1
        self.turn_casts.append(n)
        ok = super().cast_card(n, command, x, overload)
        if not ok:
            self.spells_this_turn -= 1
            self.turn_casts.pop()
            return False
        if n == "Marang River Regent" and self.marang_corrected:
            self.note("marang_mode", mode="dragon", window=self.phase)
        if noncreature:
            for _ in range(shivas):
                self.shiva()
        if n == STORM:
            for _ in range(previous):
                p = self.put(n, token=True)
                self.permanent_effects(p, n)
        return True

    def resolve_entry(self, p, n):
        super().resolve_entry(p, n)
        if n == "Marang River Regent" and self.marang_corrected:
            self.marang_bounce(p)
        if self.is_dragon(p):
            for q in list(self.pieces(0)):
                name = self.dragon_name(q)
                if name == "Roiling Dragonstorm":
                    self.remove(q, "bounce", "dragon_entered", 0)
                if name == "Lathliss, Dragon Queen" and q is not p and not p.token:
                    for _ in range(self.trigger_count(q)):
                        self.dragon_token(5, 5)
            for _ in range(self.names().count("Warstorm Surge")):
                self.dragon_damage(p, p.power)
        elif p.kind == "unit":
            for _ in range(self.names().count("Warstorm Surge")):
                self.dragon_damage(p, p.power)

    def marang_targets(self, source):
        """Rank legal opposing nonlands, including abstract engines and rocks."""
        candidates = [q for q in self.pieces() if q is not source and q.kind != "land"
                      and self.owner(q) != 0 and self.legal(q, "bounce", 0)]
        return sorted(candidates, key=lambda q: (self.value(q) + 3 * q.commander,
                                                  -int(q.token), -q.uid), reverse=True)[:2]

    def marang_bounce(self, source):
        targets = self.marang_targets(source)
        self.note("marang_bounce", targets=[q.uid for q in targets],
                  values=[round(self.value(q), 1) for q in targets])
        for q in targets:
            if self.legal(q, "bounce", 0):
                self.targeted(0, q, "bounce")

    def marang_draw_need(self):
        """Return the reason to dig, using only information available to the pilot."""
        others = [k for k in self.hand if k != "Marang River Regent"]
        lands = sum(p.kind == "land" for p in self.pieces(0))
        if lands < 7 and not any(self.land_option(k) for k in others):
            return "land_drop"
        ramp = {"Sol Ring", "Arcane Signet", "Izzet Signet", "Talisman of Creativity",
                "Fellwar Stone", "Carnelian Orb of Dragonkind", "Ruby Medallion",
                "Urza's Incubator", "Herald's Horn", "Dragonlord's Servant",
                "Dragonspeaker Shaman", "Lapis Orb of Dragonkind"}
        if lands <= 4 and not any(k in ramp for k in others):
            return "ramp"
        if sum(not self.land_option(k) for k in others) <= 2:
            return "gas"
        answers = {"Counterspell", "Arcane Denial", "An Offer You Can't Refuse",
                   "Stubborn Denial", "Strix Serenade", "Wash Away", "Deflecting Swat",
                   "Rapid Hybridization", "Reality Shift", "Resculpt", "Cyclonic Rift",
                   "Sink into Stupor", "Blasphemous Act", "Vandalblast"}
        threats = [q for q in self.pieces() if self.owner(q) != 0 and q.kind != "land"]
        if threats and max(self.value(q) for q in threats) >= 8 and not any(k in answers for k in others):
            return "interaction"
        return None

    def marang_omen_wanted(self, window):
        n = "Marang River Regent"
        if n not in self.hand or payment_plan(("3", "U"), self.sources(), self.mana_pool) is None:
            return False
        need = self.marang_draw_need()
        if not need:
            return False
        # Prefer the body when its entry trigger can remove significant threats.
        threats = [q for q in self.pieces() if self.owner(q) != 0 and q.kind != "land"
                   and self.legal(q, "bounce", 0)]
        urgent_bounce = sum(sorted((self.value(q) for q in threats), reverse=True)[:2]) >= 12
        if self.payment(n) is not None and urgent_bounce:
            return False
        if window == "end_step":
            return True
        for k in self.hand + ([COMMANDER] if self.command else []):
            if k == n or self.land_option(k):
                continue
            typ = self.data[k]["type_line"].split(" // ")[0].split(" — ")[0].split()
            if "Instant" in typ:
                continue
            if (self.card_priority(k) >= 7 and
                    self.payment(k, 2*self.command_casts if k == COMMANDER else 0) is not None):
                return False
        return True

    def cast_marang_omen(self, window):
        if not self.marang_omen_wanted(window) or not self.pay_symbols(("3", "U")):
            return False
        n = "Marang River Regent"
        self.hand.remove(n)
        self.note("cast", card=n, source_kind="omen")
        self.note("marang_mode", mode="omen", window=window, need=self.marang_draw_need(),
                  hand_after_cast=len(self.hand))
        self.spells_this_turn += 1
        self.turn_casts.append(n)
        for q in list(self.pieces(0)):
            if self.dragon_name(q) == "Hraesvelgr of the First Brood":
                for _ in range(self.trigger_count(q)):
                    self.shiva()
        if self.counter_development(0, "spell"):
            self.graveyard.append(n)
            self.note("marang_omen_countered")
            return True
        for _ in range(3):
            self.draw(n)
        self.discard_one("Coil and Catch")
        self.library.append(n)
        self.r.shuffle(self.library)
        self.note("marang_omen_resolved")
        return True

    def rift_overload_window(self, active, window):
        result = super().rift_overload_window(active, window)
        if self.marang_corrected and active and window == "end_step" and self.winner is None:
            self.cast_marang_omen(window)
        if active and window == "end_step" and self.winner is None:
            self.use_shimmer()
        return result

    def shimmer_artifacts(self):
        return [p for p in self.pieces(0) if "artifact" in p.card_types]

    def use_shimmer(self):
        """Tap two artifacts, including summoning-sick artifact creatures if useful."""
        if "Shimmer Dragon" not in self.names():
            return
        while True:
            artifacts = [p for p in self.shimmer_artifacts() if not p.tapped]
            if len(artifacts) < 2:
                break
            # Prefer artifacts without mana abilities and preserve open interaction.
            mana_ids = {s.key for s in self.sources()}
            artifacts.sort(key=lambda p: (p.uid in mana_ids, p.kind == "land",
                                           self.labels.get(p.uid) == "@Treasure", p.uid))
            pair = artifacts[:2]
            if self.phase == "main" and any(p.uid in mana_ids for p in pair):
                if self.hand or self.command:
                    break
            for p in pair:
                p.tapped = True
            self.note("activate", card="Shimmer Dragon", artifacts=[p.uid for p in pair])
            self.draw("Shimmer Dragon")
            if self.winner is not None:
                break

    def release_drain_mana(self, postcombat=False):
        turn = self.players[0].turns
        due = [(t, post) for t, post in self.drain_mana_pending
               if t < turn or (t == turn and (not post or postcombat))]
        if due:
            amount = len(due)
            for item in due:
                self.drain_mana_pending.remove(item)
            self.mana_pool.extend("C" * amount)
            self.note("mana_drain_mana", amount=amount, postcombat=postcombat)

    def modeled_stack_spell(self, why):
        """The B3 opponents expose action costs, not printed spell identities."""
        explicit = getattr(self, "stack_spell", None)
        if explicit:
            return explicit
        action = next((e for e in reversed(self.log)
                       if e.get("event") == "mana" and e.get("player") == self.active), {})
        reason = action.get("reason", why)
        value = action.get("cost", {"unit": 4, "commander": 4}.get(why, 3))
        if why == "commander":
            value = max(0, value - 2 * max(0, self.players[self.active].cmd_casts - 1))
        typ = ("creature" if why in ("unit", "commander") else
               "artifact" if reason == "ramp" else
               "sorcery" if reason in ("reanimate", "board_buff", "wipe", "routine") else
               "enchantment" if why == "engine" else "unknown")
        return typ, int(value)

    def sync_responses(self):
        super().sync_responses()
        self.players[0].answers["counter"] += sum(n in ("Mana Drain", "Swan Song") for n in self.hand)

    def answer(self, i, kind, why):
        controller = getattr(self, "stack_controller", self.active)
        if i or kind != "counter" or controller == 0:
            return super().answer(i, kind, why)
        typ, value = self.modeled_stack_spell(why)
        choices = []
        if "Mana Drain" in self.hand and self.payment("Mana Drain") is not None:
            choices.append((2 if value >= 4 else 1, "Mana Drain"))
        if ("Swan Song" in self.hand and typ in ("enchantment", "instant", "sorcery")
                and self.payment("Swan Song") is not None):
            choices.append((2, "Swan Song"))
        if not choices:
            return super().answer(i, kind, why)
        _, n = max(choices)
        if not self.pay_card(n):
            return False
        self.hand.remove(n)
        self.graveyard.append(n)
        self.last_answer = n
        self.note("cast", card=n, source_kind="spell", reason="response:" + why)
        self.note("answer", player=0, kind=kind, card=n, reason=why)
        self.spells_this_turn += 1
        self.turn_casts.append(n)
        for p in list(self.pieces(0)):
            if self.dragon_name(p) == "Hraesvelgr of the First Brood":
                for _ in range(self.trigger_count(p)):
                    self.shiva()
        if n == "Mana Drain":
            post = self.phase == "main" and self.active == 0
            self.drain_mana_pending.extend([(self.players[0].turns + (0 if post else 1), post)] * value)
            self.note("mana_drain_scheduled", amount=value, postcombat=post)
        else:
            bird = self.add(controller, "unit", 2, 2, ("flying",), token=True)
            bird.traits = tuple(set(bird.traits) | {"blue"})
        self.sync_responses()
        return True

    def extra_cast_worthy(self, n):
        if n == "Chain Reaction":
            return self.wipe_value(0) >= 4
        if n == "Raise the Palisade":
            return sum(self.value(p) for p in self.units() if self.owner(p) != 0
                       and not self.is_dragon(p)) >= 8
        return True

    def resolve_spell(self, n, x=0):
        if n == "Seize the Spoils":
            self.draw(n)
            self.draw(n)
            self.make_treasure()
        elif n == "Chain Reaction":
            amount = len(self.units())
            for p in list(self.units()):
                p.damage += amount * (2 ** self.names().count("Twinflame Tyrant") if self.owner(p) != 0 else 1)
            self.remove_many([(p, "destroy", n, 0) for p in self.units()
                              if p.damage >= p.tough and "indestructible" not in p.traits])
        elif n == "Raise the Palisade":
            for p in list(self.units()):
                if not self.is_dragon(p):
                    self.remove(p, "bounce", n, 0)
        elif n == "Will of the Temur":
            maximum = max((self.data.get(self.labels.get(p.uid), {}).get("cmc", 0)
                           for p in self.pieces(0)), default=0)
            for _ in range(int(maximum)):
                self.draw(n)
            if any(p.commander for p in self.pieces(0)):
                options = [p for p in self.units(0) if self.labels.get(p.uid) in self.data]
                if options:
                    q = self.token_copy(max(options, key=lambda p: self.value(p)))
                    if q:
                        q.power += 4 - q.base_power
                        q.tough += 4 - q.base_tough
                        q.base_power = q.base_tough = 4
                        q.traits = tuple(set(q.traits) | {"flying"})
                        q.subtypes = frozenset(set(q.subtypes) | {"Dragon"})
        elif n == "Call Forth the Tempest":
            damage = sum(self.data.get(k, {}).get("cmc", 0) for k in self.turn_casts[:-1])
            for _ in range(2):
                self.cascade(self.data[n]["cmc"])
            for p in list(self.units()):
                if self.owner(p) != 0:
                    p.damage += damage * 2**self.names().count("Twinflame Tyrant")
                    if p.damage >= p.tough:
                        self.remove(p, "destroy", n, 0)
        else:
            return super().resolve_spell(n, x)

    def cascade(self, limit):
        exiled = []
        while self.library:
            n = self.library.pop()
            if not self.land_option(n) and self.data[n]["cmc"] < limit:
                counters = {"An Offer You Can't Refuse", "Arcane Denial", "Counterspell",
                            "Stubborn Denial", "Strix Serenade", "Wash Away", "Deflecting Swat",
                            "Mana Drain", "Swan Song"}
                targeted = {"Rapid Hybridization", "Reality Shift", "Resculpt", "Sink into Stupor"}
                if n in counters or (n in targeted and not any(self.owner(p) != 0 for p in self.units())):
                    exiled.append(n)
                    break
                self.hand.append(n)
                old = self.free_cast
                self.free_cast = True
                try:
                    self.cast_card(n)
                finally:
                    self.free_cast = old
                break
            exiled.append(n)
        self.r.shuffle(exiled)
        self.library[0:0] = exiled

    def utility_actions(self):
        super().utility_actions()
        if ("Seize the Spoils" in self.hand and len(self.hand) >= 2
                and self.payment("Seize the Spoils") is not None
                and (len(self.hand) <= 4 or
                     (self.players[0].lands < 6 and not any(self.land_option(k) for k in self.hand)))):
            self.cast_card("Seize the Spoils")
        if self.phase == "main":
            self.use_shimmer()
        for p in list(self.pieces(0)):
            n = self.dragon_name(p)
            if n == "Sarkhan, Fireblood" and getattr(p, "activated_turn", -1) != self.players[0].turns:
                p.activated_turn = self.players[0].turns
                if p.loyalty >= 7:
                    p.loyalty -= 7
                    for _ in range(4):
                        self.dragon_token(5, 5)
                elif self.hand and len(self.hand) >= 4:
                    p.loyalty += 1
                    if self.discard_one(n):
                        self.draw(n)
                else:
                    p.loyalty += 1
                    self.dragon_mana.extend("RR")
            if n == REFLECTION and not p.tapped:
                targets = [q for q in self.units(0) if q is not p and
                           "Legendary" not in self.data.get(self.labels.get(q.uid), {}).get("type_line", "").split()]
                if targets:
                    p.tapped = True
                    if self.pay_generic(1):
                        q = self.token_copy(max(targets, key=self.value), haste=True)
                        if q:
                            self.end_tokens.append(q)
                    else:
                        p.tapped = False
        # Marang's Omen is a separate spell mode.
        if self.marang_corrected:
            self.cast_marang_omen("main")
        elif "Marang River Regent" in self.hand and len(self.hand) <= 3:
            if self.pay_symbols(("3", "U")):
                self.hand.remove("Marang River Regent")
                self.note("cast", card="Marang River Regent", source_kind="omen")
                for _ in range(3):
                    self.draw("Marang River Regent")
                self.discard_one("Marang River Regent")
                self.library.append("Marang River Regent")
                self.r.shuffle(self.library)

    def after_attackers(self, active, attacks):
        super().after_attackers(active, attacks)
        if "Blast-Furnace Hellkite" in self.names():
            self.blast_grants = getattr(self, "blast_grants", [])
            for p, target in attacks:
                if target != 0 and "double" not in p.traits:
                    p.traits = tuple(set(p.traits) | {"double"})
                    self.blast_grants.append(p)
        if active:
            return
        total = sum(p.power for p, _ in attacks)
        if any(self.dragon_name(p) == "Desert Were-Worm" for p in self.pieces(0)) and total >= 12:
            turn = self.players[0].turns
            if getattr(self, "were_combat_turn", -1) != turn:
                self.were_combat_turn = turn
                for p, _ in attacks:
                    p.tapped = False
                self.extra_combats += 1
        for p, target in list(attacks):
            n = self.dragon_name(p)
            if n == "@GoblinShaman":
                self.make_treasure()
            if n == "Drakuseth, Maw of Flames":
                self.dragon_damage(p, 4)
                for _ in range(2):
                    self.dragon_damage(p, 3)
            if n == "Tyrant's Familiar" and getattr(p, "lieutenant", False):
                targets = self.units(target)
                if targets:
                    q = max(targets, key=self.value)
                    q.damage += 7
                    if q.damage >= q.tough:
                        self.remove(q, "destroy", n, 0)
        dragon_defenders = {target for p, target in attacks if self.is_dragon(p)}
        for q in self.pieces(0):
            if self.dragon_name(q) != "Firkraag, Cunning Instigator":
                continue
            for target in sorted(dragon_defenders):
                for _ in range(self.trigger_count(q)):
                    targets = [p for p in self.units(target) if self.legal(p, "goad", 0)]
                    if targets:
                        t = max(targets, key=self.value)
                        t.goad_until = self.players[0].turns
                        self.note("goad", target=t.uid, player=target)

    def after_damage_step(self, active, hits, step, snapshot):
        super().after_damage_step(active, hits, step, snapshot)
        if active:
            for p, target, amount in hits:
                if amount > 0 and target != 0 and getattr(p, "goad_until", -1) >= self.players[0].turns:
                    for q in self.pieces(0):
                        if self.dragon_name(q) == "Firkraag, Cunning Instigator":
                            q.power += 1
                            q.tough += 1
                            self.draw("Firkraag, Cunning Instigator")
            return
        for p, target, amount in hits:
            if amount <= 0:
                continue
            n = self.dragon_name(p)
            if n == "Balefire Dragon":
                for q in list(self.units(target)):
                    q.damage += amount
                    if q.damage >= q.tough:
                        self.remove(q, "destroy", n, 0)
            if getattr(p, "goad_until", -1) >= self.players[0].turns:
                for q in self.pieces(0):
                    if self.dragon_name(q) == "Firkraag, Cunning Instigator":
                        q.power += 1
                        q.tough += 1
                        self.draw("Firkraag, Cunning Instigator")

    def can_block(self, a, b):
        return "unblockable" not in a.traits and super().can_block(a, b)

    def legal(self, x, mode, actor):
        if (self.owner(x) == 0 and actor != 0 and self.dragon_name(x) == "Shimmer Dragon"
                and len(self.shimmer_artifacts()) >= 4):
            return False
        if self.owner(x) == 0 and actor != 0 and self.is_dragon(x) and not x.tapped:
            if "Dragonologist" in self.names():
                return False
        return super().legal(x, mode, actor)

    def policy_attackers(self, i, candidates, foes, blocks_for):
        attackers, focus = super().policy_attackers(i, candidates, foes, blocks_for)
        if i:
            for p in candidates:
                if getattr(p, "goad_until", -1) >= self.players[0].turns and p not in attackers:
                    attackers.append(p)
        return attackers, focus

    def policy_bonus(self, i, j, a, bs, damage, lethal, forced):
        bonus = super().policy_bonus(i, j, a, bs, damage, lethal, forced)
        if bonus is None:
            return None
        if i and getattr(a, "goad_until", -1) >= self.players[0].turns:
            if j != 0 and any(k not in (0, i) for k in self.live()):
                return bonus + 100
        return bonus

    def after_opponent_start(self, i):
        stun = getattr(self, "test_stun", {})
        if stun.get(i, 0):
            self.players[i].mana = max(0, self.players[i].mana - 1)
            stun[i] -= 1
            self.note("stun_counter_removed", player=i)

    def combat(self, i):
        if i and "Blast-Furnace Hellkite" in self.hand and self.offering_choice("Blast-Furnace Hellkite"):
            self.cast_card("Blast-Furnace Hellkite")
        try:
            result = super().combat(i)
            if i == 0:
                self.release_drain_mana(postcombat=True)
            return result
        finally:
            for p in getattr(self, "blast_grants", []):
                p.traits = tuple(t for t in p.traits if t != "double")
            self.blast_grants = []

    def own_turn(self):
        self.spells_this_turn = 0
        self.turn_casts = []
        self._start_life = {i: self.players[i].life for i in self.live()}
        super().own_turn()
        for p in self.test_pumps:
            if self.owner(p) == 0:
                p.power -= 1
                p.traits = tuple(t for t in p.traits if t != "unblockable")
        self.test_pumps.clear()
        for p in self.end_tokens:
            if self.owner(p) == 0:
                self.remove(p, "sacrifice", "Reflection of Kiki-Jiki", 0)
        self.end_tokens.clear()
        self.dragon_mana.clear()
