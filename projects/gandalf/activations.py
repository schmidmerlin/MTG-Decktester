"""Activated abilities and pilot choices, using actual battlefield objects."""
from .rules import Pending, GANDALF


class ActivatedAbilities:
    def tap_ability_ready(self, p):
        return (self.owner(p) == 0 and not p.tapped
                and (p.entered < self.players[0].turns or "haste" in p.traits))

    def activate_azami(self, azami, wizard):
        if (self.permanent_name(azami) != "Azami, Lady of Scrolls" or self.owner(azami) != 0
                or self.owner(wizard) != 0 or wizard.tapped or wizard.kind != "unit"
                or not self.has_type(wizard, "Wizard")):
            return False
        wizard.tapped = True
        self.pending_gandalf.append(Pending("Azami draw", lambda: self.draw("Azami")))
        return True

    def activate_kitsa_loot(self, kitsa):
        if self.permanent_name(kitsa) != "Kitsa, Otterball Elite" or not self.tap_ability_ready(kitsa):
            return False
        kitsa.tapped = True
        self.pending_gandalf.append(Pending("Kitsa loot", self.loot_one))
        return True

    def activate_kitsa_copy(self, kitsa, target):
        if (self.permanent_name(kitsa) != "Kitsa, Otterball Elite"
                or not self.tap_ability_ready(kitsa) or kitsa.power < 3
                or target.kind != "spell" or target not in self.pending_gandalf
                or not getattr(target, "spell_key", None)):
            return False
        if not self.pay_cost("{2}"):
            return False
        kitsa.tapped = True
        self.pending_gandalf.append(Pending("Kitsa copy", lambda:
            self.copy_fixture_spell(target.spell_key, target.spell_plan)))
        return True

    def equip_wizard_gear(self, gear, creature):
        name = self.permanent_name(gear)
        if (name not in ("Glamdring, Foe-hammer", "Wizard's Staff")
                or self.owner(gear) != 0 or self.owner(creature) != 0 or creature.kind != "unit"
                or self.phase != "main" or not self.legal(creature, "equip", 0)):
            return False
        cost = "{1}" if name == "Wizard's Staff" and self.has_type(creature, "Wizard") else "{2}" if name == "Glamdring, Foe-hammer" else "{3}"
        if not self.pay_cost(cost):
            return False
        gear.attached_to = creature.uid
        self.note("equip", card=name, target=creature.uid)
        self.refresh_stats()
        return True

    def activate_glen(self, p, target):
        if self.permanent_name(p) != "Glen Elendra Archmage" or self.owner(p) != 0 or not target:
            return False
        if "Creature" in target.get("types", ()):
            return False
        if not self.pay_cost("{U}"):
            return False
        persist = not getattr(p, "minus_counters", 0)
        self.remove(p, "sacrifice", "Glen Elendra Archmage", 0)
        if persist:
            def return_persist():
                name = "Glen Elendra Archmage"
                if name in self.graveyard:
                    self.graveyard.remove(name)
                    q = self.put(name)
                    q.minus_counters = 1
                    self.refresh_stats()
            self.pending_gandalf.append(Pending("persist", return_persist))
        return True

    def use_utility(self):
        for p in list(self.pieces(0)):
            n = self.permanent_name(p)
            if n == "Kaza, Roil Chaser" and self.hand and any(
                    {"Instant", "Sorcery"} & set(self.data[k]["type_line"].split()) for k in self.hand):
                self.activate_kaza(p)
            if n == "Azami, Lady of Scrolls" and len(self.hand) < 5:
                wizards = sorted((q for q in self.units(0) if self.has_type(q, "Wizard") and not q.tapped),
                                 key=lambda q: (self.ready(q), q.power))
                for q in wizards:
                    if len(self.hand) >= 5:
                        break
                    if self.activate_azami(p, q):
                        self.resolve_gandalf_triggers()
            if n == "Kitsa, Otterball Elite" and len(self.hand) < 4:
                if self.activate_kitsa_loot(p):
                    self.resolve_gandalf_triggers()
            if n in ("Glamdring, Foe-hammer", "Wizard's Staff") and not p.attached_to:
                options = self.units(0)
                if options:
                    q = max(options, key=lambda q: (self.has_type(q, "Wizard"), q.commander, q.power))
                    self.equip_wizard_gear(p, q)
            if n == "Raff, Weatherlight Stalwart" and len(self.units(0)) >= 2 and self.can_pay("{3}{W}{W}") and ("raff", p.uid) not in self.turn_flags:
                if self.activate_rapp(p):
                    self.turn_flags.add(("raff", p.uid))
                    self.resolve_gandalf_triggers()
            if n == "Minas Tirith" and sum(getattr(q, "attacked_turn", False) for q in self.units(0)) >= 2 and not p.tapped:
                p.tapped = True
                if self.pay_cost("{1}{W}"):
                    self.draw("Minas Tirith")
                else:
                    p.tapped = False
            if n == "Venat, Heart of Hydaelyn" and self.phase == "main" and self.tap_ability_ready(p):
                targets = [q for q in self.pieces() if self.owner(q) != 0 and q.kind != "land"]
                if targets and self.pay_cost("{7}"):
                    p.tapped = True
                    self.remove(max(targets, key=self.value), "exile", n, 0)
                    self.transform(p)

    def activate_rapp(self, p):
        if self.permanent_name(p) != "Raff, Weatherlight Stalwart" or self.owner(p) != 0:
            return False
        if not self.pay_cost("{3}{W}{W}"):
            return False
        self.pending_gandalf.append(Pending("Raff anthem", lambda: [
            self.boost(q, 1, 1, ("vigilance",)) for q in self.units(0)]))
        return True

    def activate_riptide(self, land, wizard):
        if (self.permanent_name(land) != "Riptide Laboratory" or land.tapped
                or self.owner(wizard) != 0 or wizard.kind != "unit"
                or not self.has_type(wizard, "Wizard") or not self.legal(wizard, "bounce", 0)):
            return False
        land.tapped = True
        if not self.pay_cost("{1}{U}"):
            land.tapped = False
            return False
        self.pending_gandalf.append(Pending("Riptide bounce",
            lambda: self.remove(wizard, "bounce", "Riptide Laboratory", 0)
            if self.owner(wizard) == 0 else None))
        return True

    def channel(self, key, target):
        if key not in self.hand or key not in ("Eiganjo, Seat of the Empire", "Otawara, Soaring City"):
            return False
        if self.owner(target) is None or not self.legal(target, "channel", 0):
            return False
        if key.startswith("Eiganjo"):
            if not getattr(target, "attacking", False) and not getattr(target, "blocking", False):
                return False
            cost = "{2}{W}"
        else:
            if target.kind not in ("unit", "engine", "gear", "walker", "mana_rock"):
                return False
            cost = "{3}{U}"
        legends = sum("Legendary" in self.permanent_data(p).get("type_line", "").split()
                      for p in self.units(0))
        if not self.pay_cost(cost, reduction=legends):
            return False
        self.hand.remove(key)
        self.graveyard.append(key)
        if key.startswith("Eiganjo"):
            self.pending_gandalf.append(Pending("Eiganjo channel",
                lambda: self.deal_to_piece(target, 4, key)))
        else:
            self.pending_gandalf.append(Pending("Otawara channel",
                lambda: self.remove(target, "bounce", key, 0) if self.owner(target) is not None else None))
        return True

    def activate_spirit_mana(self, spirit):
        if self.owner(spirit) != 0 or not self.has_type(spirit, "Spirit") or not any(
                self.permanent_name(p) == "Kykar, Wind's Fury" for p in self.pieces(0)):
            return False
        self.remove(spirit, "sacrifice", "Kykar", 0)
        self.mana_pool.append("R")
        return True

    def try_accelerate(self):
        """Try a mana ability only when it unlocks an actual cast from hand."""
        from .rules import spell_face, spell_type
        candidates = []
        for p in self.pieces(0):
            if p.tapped:
                continue
            n = self.permanent_name(p)
            if n == "Izzet Signet":
                candidates.append(lambda p=p: self.activate_izzet_signet(p))
            if n == "Three Tree City":
                for color in "WUR":
                    candidates.append(lambda p=p, c=color: self.activate_tree_city(p, c))
            if n == "Vivi Ornitier" and p.power > 0:
                for color in "UR":
                    candidates.append(lambda p=p, c=color: self.activate_vivi(p, c * p.power))
            if n == "Relic of Legends":
                for q in self.units(0):
                    if not q.tapped and "Legendary" in self.permanent_data(q).get("type_line", "").split():
                        for color in "WUR":
                            candidates.append(lambda p=p, q=q, c=color: self.activate_relic_legend(p, q, c))
        for action in candidates:
            board = list(self.players[0].board)
            taps = [(p, p.tapped, getattr(p, "mana_used_turn", None)) for p in board]
            pool, grave, exile = list(self.mana_pool), list(self.graveyard), list(self.exile)
            life, loglen = self.players[0].life, len(self.log)
            if action():
                for k in self.hand + ([GANDALF] if self.command else []):
                    typ = spell_type(self.data[k]).split()
                    if "Land" in typ or self.hold_spell(k):
                        continue
                    cost = spell_face(self.data[k]).get("mana_cost", "")
                    reduction = self.spell_reduction(k) + (len(self.units()) if k == "Blasphemous Act" else 0)
                    if self.can_pay(cost, card=k, tax=2*self.command_casts if k == GANDALF else 0,
                                    reduction=reduction):
                        return True
            self.players[0].board[:] = board
            self.players[0].life = life
            self.mana_pool[:] = pool
            self.graveyard[:], self.exile[:] = grave, exile
            del self.log[loglen:]
            for p, tapped, used in taps:
                p.tapped = tapped
                if used is None:
                    if hasattr(p, "mana_used_turn"):
                        del p.mana_used_turn
                else:
                    p.mana_used_turn = used
        return False

    def convoke_plan(self, printed):
        from .mana import cost_symbols
        symbols = cost_symbols(printed)
        pool = list(symbols)
        creatures = sorted((p for p in self.units(0) if not p.tapped),
                           key=lambda p: (self.ready(p), p.power))
        tapped = []
        for p in creatures:
            colors = self.permanent_data(p).get("colors", ())
            color = next((c for c in pool if c in colors), None)
            if color is not None:
                pool.remove(color)
                tapped.append(p)
        for p in creatures:
            if p in tapped:
                continue
            idx = next((i for i, c in enumerate(pool) if c.isdigit() and int(c) > 0), None)
            if idx is None:
                break
            value = int(pool[idx]) - 1
            if value:
                pool[idx] = str(value)
            else:
                pool.pop(idx)
            tapped.append(p)
        rest = "".join("{" + s + "}" for s in pool)
        return tapped, rest
