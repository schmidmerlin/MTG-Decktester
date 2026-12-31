"""MDFC rules for the isolated Witch Enchanter comparison."""
from .gc_explore_rules import GcPilot
from .review_mana import BASE

WITCH = 'Witch Enchanter // Witch-Blessed Meadow'
FELL = 'Fell the Profane // Fell Mire'
# Land face only. It has no basic land types.
BASE['Witch-Blessed Meadow'] = 'W'


class WitchPilot(GcPilot):
    @staticmethod
    def land_face(name):
        return 'Witch-Blessed Meadow' if name == WITCH else GcPilot.land_face(name)

    def land_play(self, key, **kwargs):
        if key.rsplit('#', 1)[0] != WITCH:
            return super().land_play(key, **kwargs)
        # Match the existing pay-3-life MDFC land policy.
        pay = kwargs.get('pay_life', True) and self.players[0].life > 8
        if pay:
            self.players[0].life -= 3
        x = self.add(0, 'land')
        self.ids[x.uid] = key
        x.card_types = {'land'}
        x.tapped = not pay
        self.players[0].lands += 1
        self.zones.move(key, 'battlefield')
        self.note('land', card=key, tapped=not pay, life=3 if pay else 0,
                  fetched=kwargs.get('fetched', False))
        self.sync_mana()
        return True

    def entered(self, entering):
        with self.event_batch():
            super().entered(entering)
            if self.name(entering) != WITCH or entering.kind != 'unit':
                return
            choices = [x for x in self.pieces() if self.owner(x) != 0
                       and {'artifact', 'enchantment'} & set(x.card_types)
                       and self.legal(x, 'destroy', 0)]
            if not choices:
                return
            target = self.choose_target(0, choices)
            self.queue_ability(entering, WITCH, lambda: self.targeted(0, target, 'destroy')
                               if self.owner(target) is not None else None)
