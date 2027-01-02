"""Live Zurgo pilot paths for the five requested candidates."""
from .randomswap_rules import RandomswapPilot
from .integration_spells import SPELLS, REMOVAL

SPELLS.add('Deadly Rollick')
REMOVAL.add('Deadly Rollick')


class NewCombatPilot(RandomswapPilot):
    def reset_turn(self):
        super().reset_turn()
        self.spells_this_turn = {}

    def record_spell(self, i):
        counts = getattr(self, 'spells_this_turn', None)
        if counts is None:
            self.spells_this_turn = counts = {}
        counts[i] = counts.get(i, 0) + 1
        if counts[i] == 2:
            with self.event_batch():
                for s in self.permanents_named('Lotho, Corrupt Shirriff'):
                    def lotho():
                        self.change_life(0, -1)
                        self.treasure()
                    self.queue_ability(s, 'Lotho, Corrupt Shirriff', lotho)
    def counter_development(self, i, kind):
        self.record_spell(i)
        if i == 0 and (self.permanents_named('Hexing Squelcher') or
                       getattr(self, '_casting_hexing', False)):
            self.note('uncounterable', player=i, kind=kind)
            return False
        return super().counter_development(i, kind)

    def answer(self, i, kind, why):
        result = super().answer(i, kind, why)
        if result and i and kind in ('counter', 'remove', 'wipe', 'protect'):
            self.record_spell(i)
        return result

    def cast_opponent_spell(self, card, effect):
        return super().cast_opponent_spell(card, lambda: (self.record_spell(card.owner), effect()))

    def resolve_cast(self, key, name, *args):
        old = getattr(self, '_casting_hexing', False)
        self._casting_hexing = name == 'Hexing Squelcher'
        try:
            return super().resolve_cast(key, name, *args)
        finally:
            self._casting_hexing = old

    def intercept(self, i, why, targets):
        # Ward triggers only on targeting, never on a non-targeted wipe.
        if i != 0 and why == 'removal':
            for x in targets:
                if (self.owner(x) == 0 and x.kind == 'unit' and
                    self.permanents_named('Hexing Squelcher')):
                    for _ in self.permanents_named('Hexing Squelcher'):
                        if self.players[i].life <= 2:
                            self.note('ward_counter', player=i, id=x.uid)
                            return True
                        self.change_life(i, -2)
                        self.note('ward_paid', player=i, id=x.uid)
        return super().intercept(i, why, targets)

    def spell_candidates(self, name):
        if name == 'Deadly Rollick':
            return [x for x in self.units() if self.owner(x) != 0 and self.legal(x, 'exile', 0)]
        return super().spell_candidates(name)

    def pay_spell(self, name, cost, why, x=0):
        if name == 'Deadly Rollick' and any(u.commander for u in self.units(0)):
            cost = ''
            self.note('rollick_free')
        return super().pay_spell(name, cost, why, x)

    def resolve_spell(self, name, target=None, **kwargs):
        if name == 'Deadly Rollick':
            if target in self.spell_candidates(name):
                self.targeted(0, target, 'exile')
            return
        return super().resolve_spell(name, target, **kwargs)

    def after_attackers(self, i, attacks):
        if i != 0 or len(attacks) < 2:
            return super().after_attackers(i, attacks)
        with self.event_batch():
            for s in self.permanents_named('Chivalric Alliance'):
                self.queue_ability(s, 'Chivalric Alliance', lambda: self.draw('Chivalric Alliance'),
                                   attack=True, caused_by_self=False)
            return super().after_attackers(i, attacks)

    def activate_alliance(self):
        for s in self.permanents_named('Chivalric Alliance'):
            while self.hand and self.mana_plan('{2}') is not None:
                # Preserve lands needed for development and playable spells.
                lands = sum(self.cards[k]['kind'] == 'land' for k in self.hand)
                choices = [k for k in self.hand if
                           (self.cards[k]['kind'] == 'land' and
                            len(self.lands()) + lands > 5)]
                if not choices:
                    break
                key = choices[0]
                if not self.pay_mana('{2}', why='Chivalric Alliance'):
                    break
                self.discard_from_hand(key, 'Chivalric Alliance')
                self.token('Knight', 2, 2, ('white', 'blue'), traits=('vigilance',), types=('Knight',))
                self.note('alliance_activate')

    def play_main(self, allow_land=True):
        result = super().play_main(allow_land)
        self.activate_alliance()
        return result

    def sideboard_upkeep(self):
        result = super().sideboard_upkeep()
        if self.active == 0:
            with self.event_batch():
                for s in self.permanents_named('Bitterbloom Bearer'):
                    def bearer():
                        self.change_life(0, -1)
                        self.token('Faerie', 1, 1, ('blue', 'black'), traits=('flying',), types=('Faerie',))
                    self.queue_ability(s, 'Bitterbloom Bearer', bearer)
        return result

    def allow_main_cast(self, name):
        if name == 'Bitterbloom Bearer':
            return False
        return super().allow_main_cast(name)

    def finish(self):
        if self.active != 0 and self.winner is None and self.players[0].alive:
            for key in list(self.hand):
                if (self.cards[key]['name'] == 'Bitterbloom Bearer' and
                        self.mana_plan('{B}{B}') is not None and self.preserves_response('{B}{B}')):
                    if self.cast_action(key):
                        self.note('bitterbloom_flash')
        return super().finish()
