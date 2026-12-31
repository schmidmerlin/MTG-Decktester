"""Conserve attackers when discretionary Wizard activations have low value."""
from .strategy import StrategicPilot
from .rules import spell_face, spell_type


class CombatAwarePilot(StrategicPilot):
    def before_attack(self):
        return self.active == 0 and self.phase == "main" and getattr(self, "window", "") == "precombat"

    def needs_cards(self):
        return len(self.hand) <= 2 or (
            len(self.own_lands()) < 4 and not any(self.is_land_option(k) for k in self.hand))

    def activate_azami(self, azami, wizard):
        if self.before_attack() and self.ready(wizard) and not self.needs_cards():
            return False
        return super().activate_azami(azami, wizard)

    def activate_kitsa_loot(self, kitsa):
        if self.before_attack() and self.ready(kitsa) and not self.needs_cards():
            return False
        return super().activate_kitsa_loot(kitsa)

    def activate_kaza(self, kaza):
        if self.before_attack() and self.ready(kaza):
            options = []
            for k in self.hand:
                if not {"Instant", "Sorcery"} & set(spell_type(self.data[k]).split()):
                    continue
                cost = spell_face(self.data[k]).get("mana_cost", "")
                reduction = self.spell_reduction(k)
                if not self.plan_spell(k):
                    continue
                unlocks = (not self.can_pay(cost, card=k, reduction=reduction)
                           and self.can_pay(cost, card=k, reduction=reduction + self.wizard_count()))
                if unlocks:
                    options.append(k)
            if not options:
                return False
        return super().activate_kaza(kaza)
