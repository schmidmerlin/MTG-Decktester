"""Pilot decisions for sacrifice mana, protection and activated abilities."""
from .integration_cards import ELSPETH


class ResourceRules:
    def weaken(self, target, amount, *, counters=False):
        if counters:
            target.minus_counters = getattr(target, 'minus_counters', 0) + amount
        else:
            target.temporary_minus = getattr(target, 'temporary_minus', 0) + amount
        target.power -= amount
        target.tough -= amount
        if target.tough <= 0:
            self.remove(target, 'die', 'minus_toughness', 0)

    def sacrifice(self, outlet, victim, color='B'):
        if self.name(outlet) == 'Warren Soultrader' and self.life_locked():
            return False
        with self.event_batch():
            return super().sacrifice(outlet, victim, color)

    def mana_outlets(self):
        return [x for x in self.players[0].board if not x.phased and
                self.name(x) in ("Ashnod's Altar", 'Phyrexian Altar',
                                 'Warren Soultrader', 'Phyrexian Tower')]

    def extra_mana_plan(self, cost):
        # Only expend expendable tokens. Simulate the mana before paying costs.
        victims = sorted((x for x in self.units(0) if x.token and x.uid not in self.attacking),
                         key=self.value)
        if not victims:
            return []
        saved = list(self.floating)
        plan = []
        tapped = []
        try:
            for outlet in self.mana_outlets():
                n = self.name(outlet)
                if n == 'Phyrexian Tower' and outlet.tapped:
                    continue
                if n == 'Warren Soultrader' and (self.players[0].life <= 6 or self.life_locked()):
                    continue
                for victim in victims:
                    if n == 'Phyrexian Tower' and outlet in tapped:
                        break
                    if any(v is victim for _, v, _ in plan) or victim is outlet:
                        continue
                    color = next((c for c in 'WBR' if '{' + c + '}' in cost), 'B')
                    plan.append((outlet, victim, color))
                    self.floating.extend("CC" if n == "Ashnod's Altar" else
                                         "BB" if n == 'Phyrexian Tower' else color if n == 'Phyrexian Altar'
                                         else color)
                    if n == 'Warren Soultrader':
                        # A Treasure provides the selected colour. It is spent
                        # immediately if needed by the payment.
                        pass
                    if n == 'Phyrexian Tower':
                        outlet.tapped = True
                        tapped.append(outlet)
                    if self.mana_plan(cost) is not None:
                        return list(plan)
                    if len(plan) >= 3:
                        return []
            return []
        finally:
            self.floating = saved
            for x in tapped:
                x.tapped = False

    def pay_spell(self, name, cost, why, x=0):
        actual = cost.replace('{X}', '{%d}' % x)
        if name not in ('Clever Concealment', 'Flawless Maneuver', 'Deflecting Swat') and (
                self.mana_plan(actual) is None and not self.arena_plan(name, actual)):
            plan = self.extra_mana_plan(actual)
            if plan:
                for outlet, victim, color in plan:
                    if self.owner(outlet) != 0 or self.owner(victim) != 0:
                        return False
                    if not self.sacrifice(outlet, victim, color=color):
                        return False
        return super().pay_spell(name, cost, why, x)

    def protect_mondrak(self, targets, mode):
        if mode != 'destroy':
            return False
        for source in self.permanents_named('Mondrak, Glory Dominus'):
            if source not in targets or 'indestructible' in source.traits:
                continue
            victims = sorted((x for x in self.units(0) if x is not source and x.token), key=self.value)
            if len(victims) < 2:
                continue
            payment = next(((cost, life) for cost, life in (('{1}{W}{W}', 0), ('{1}{W}', 2), ('{1}', 4))
                            if self.mana_plan(cost) is not None and
                            (not life or self.players[0].life > life + 3 and not self.life_locked())), None)
            if payment:
                cost, life = payment
                self.pay_mana(cost, why='Mondrak')
                self.change_life(0, -life)
                with self.event_batch():
                    self.remove_many([(v, 'sacrifice', 'Mondrak', 0) for v in victims[:2]])
                    source.base_traits += ('indestructible',)
                    self.refresh_board()
                return True
        return False

    def activate_pumps(self):
        for source in self.permanents_named('Purphoros, God of the Forge'):
            if not self.units(0) or self.players[0].mana < 3:
                continue
            damage = sum(x.power for x in self.units(0) if x.uid in self.attacking)
            if damage and any(self.players[i].life <= damage + len(self.attacking)
                              for i in self.live() if i != 0):
                if self.pay_mana('{2}{R}', why='Purphoros'):
                    for x in self.units(0):
                        self.temp_power[x.uid] = self.temp_power.get(x.uid, 0) + 1
                    self.refresh_board()

    def activate_stadium(self):
        for source in self.permanents_named('Stadium Headliner'):
            targets = [x for x in self.units() if self.owner(x) != 0 and self.legal(x, 'destroy', 0)
                       and x.tough - x.damage <= len(self.units(0)) - 1]
            if targets and self.pay_mana('{1}{R}', why='Stadium Headliner'):
                target = self.choose_target(0, targets)
                self.sacrifice_for_cost(source, 'Stadium Headliner')
                target.damage += len(self.units(0))
                if target.damage >= target.tough:
                    self.remove(target, 'destroy', 'Stadium Headliner', 0)

    def proliferate(self, selected):
        for x in selected:
            if self.owner(x) is None:
                continue
            if getattr(x, 'plus_counters', 0):
                x.plus_counters += 1
            if getattr(x, 'minus_counters', 0):
                x.minus_counters += 1
            if getattr(x, 'quest', 0):
                x.quest += 1
            if getattr(x, 'loyalty', 0):
                x.loyalty += 1
        self.refresh_board()

    def activate_proliferate(self):
        if not self.permanents_named('Yawgmoth, Thran Physician') or not self.hand:
            return
        selected = [x for x in self.players[0].board if getattr(x, 'plus_counters', 0)
                    or getattr(x, 'quest', 0) or getattr(x, 'loyalty', 0)]
        if not selected:
            return
        discard = max(self.hand, key=lambda k: self.cards[k]['cost'])
        if self.cards[discard]['cost'] >= 5 and self.pay_mana('{B}{B}', why='proliferate'):
            self.discard_from_hand(discard, 'proliferate')
            self.proliferate(selected)
