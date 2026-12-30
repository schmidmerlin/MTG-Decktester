"""Mana experiment rules layered on the Zurgo Python pilot."""
from dataclasses import replace
from .sideboard_rules import SideboardB4
from .review_mana import BASE, FETCH

class ManaMatrixRules:
    def land_context(self, exclude=None):
        ctx = super().land_context(exclude)
        return replace(ctx, own_turn=max(1, self.players[0].turns),
                       opponent_lands=sum(p.lands for p in self.players[1:] if p.alive))

    def land_mana(self, piece):
        n = self.land_face(self.name(piece))
        if n == 'Ancient Tomb':
            return ('CC',)
        if n == 'Starting Town':
            return tuple('CWBR')
        if n == 'Gemstone Caverns' and getattr(piece, 'luck', False):
            return tuple('WBR')
        return super().land_mana(piece)

    def mana_sources(self):
        sources = super().mana_sources()
        for x in self.players[0].board:
            if not x.tapped and not x.phased and self.name(x) == 'Lotus Petal':
                if not any(p is x for p, _ in sources):
                    sources.append((x, tuple('WBR')))
        return sources

    def pay_mana(self, cost, tax=0, why='cast'):
        plan = self.mana_plan(cost, tax)
        if plan is None:
            return False
        sources, _ = plan
        result = super().pay_mana(cost, tax, why)
        if result:
            for x, out in sources:
                n = self.name(x)
                if n == 'Ancient Tomb' and not self.damage_prevented(0):
                    self.change_life(0, -2)
                    self.note('damage', source=n, amount=2, player=0)
                elif n == 'Starting Town' and out != 'C':
                    self.change_life(0, -1)
                elif n == 'Lotus Petal':
                    self.remove(x, 'sacrifice', 'lotus_petal_mana', 0)
            self.sync_mana()
        return result

    def prepare_sideboard(self, data, names):
        super().prepare_sideboard(data, names)
        # The caller supplies the actual seat before the opening hand is processed.
        if getattr(self, 'starting_seat', 0) and 'Gemstone Caverns' in names:
            key = next((k for k in self.hand if self.cards[k]['name'] == 'Gemstone Caverns'), None)
            if key and len(self.hand) > 1:
                exile = max((k for k in self.hand if k != key),
                            key=lambda k: (self.cards[k]['kind'] == 'land', self.cards[k]['cost']))
                self.hand.remove(exile)
                self.zones.move(exile, 'exile')
                self.hand.remove(key)
                if self.land_play(key):
                    land = next(x for x in self.lands() if self.ids.get(x.uid) == key)
                    land.luck = True
                    self.sync_mana()
                    self.note('opening_caverns', card=key, exiled=exile)

    def land_play(self, key, **kwargs):
        name = key.rsplit('#', 1)[0]
        result = super().land_play(key, **kwargs)
        if not result:
            return result
        if name in FETCH:
            self.zones.move(key, 'graveyard')
        if name in ('Elegant Parlor', 'Raucous Theater') and self.library:
            with self.event_batch():
                top = self.library[-1]
                if self.cards[top]['kind'] == 'land' and len(self.lands()) >= 5:
                    self.graveyard.append(self.library.pop())
                    self.zones.move(top, 'graveyard')
                self.note('surveil', card=name)
        if name == 'Bojuka Bog':
            living = [i for i in self.live() if i != 0]
            if living:
                seat = max(living, key=lambda i: self.players[i].lands)
                def exile_graveyard():
                    for card in list(self.opponent_cards):
                        if card.owner == seat and card.zone == 'graveyard':
                            self.opponent_move(card, 'exile')
                    self.note('graveyard_exile', player=seat, source=name)
                self.push(name, exile_graveyard)
                self.resolve_pending()
        return result

    def play_main(self, allow_land=True):
        # Activate before combat only if an attack is possible and the cost is payable.
        if getattr(self, 'phase', '') == 'main' and any(self.ready(u) for u in self.units(0)):
            for x in self.permanents_named('Dalkovan Encampment'):
                if not x.tapped:
                    x.tapped = True
                    if self.pay_mana('{2}{W}', why='Dalkovan Encampment'):
                        x.dalkovan_active = True
                        self.note('activate', card='Dalkovan Encampment')
                    else:
                        x.tapped = False
                    self.sync_mana()
        # Vault is useful with an attack and enough mana to pay its full cost.
        if getattr(self, 'phase', '') == 'main' and any(self.ready(u) for u in self.units(0)):
            for x in self.permanents_named('Vault of the Archangel'):
                if not x.tapped:
                    x.tapped = True
                    if self.pay_mana('{2}{W}{B}', why='Vault of the Archangel'):
                        for u in self.units(0):
                            self.grant_trait(u, 'deathtouch')
                            self.grant_trait(u, 'lifelink')
                        self.note('activate', card='Vault of the Archangel')
                        self.refresh_board()
                    else:
                        x.tapped = False
        return super().play_main(allow_land)

    def after_attackers(self, i, attacks):
        result = super().after_attackers(i, attacks)
        if i == 0 and attacks:
            defender = attacks[0][1]
            for x in self.permanents_named('Dalkovan Encampment'):
                if getattr(x, 'dalkovan_active', False):
                    self.queue_ability(x, 'Dalkovan Encampment',
                        lambda d=defender: self.add_attack_tokens(
                            attacks, 'Warrior', 1, 1, ('red',), d, 2, delayed=True, types=('Warrior',)),
                        attack=True)
        return result

    def finish(self):
        for x in self.permanents_named('Dalkovan Encampment'):
            x.dalkovan_active = False
        return super().finish()

class ManaMatrixB4(ManaMatrixRules, SideboardB4):
    pass
