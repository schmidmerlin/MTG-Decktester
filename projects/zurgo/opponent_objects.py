"""Optional explicit opponent objects for Zurgo's sideboard interaction windows.

The Lab remains responsible for opponent resource and action decisions. These
objects describe the cards used in a window and their destinations.
"""
from dataclasses import dataclass, field


@dataclass(eq=False)
class OpponentCard:
    name: str
    owner: int
    colors: frozenset = field(default_factory=frozenset)
    types: frozenset = field(default_factory=frozenset)
    zone: str = 'library'
    void: bool = False


class OpponentObjects:
    def init_opponent_objects(self):
        self.opponent_cards = []
        self.opponent_search_controller = None
        self.opponent_spell = None
        self.opponent_cast_permissions = {}
        self.foreign_keys = {}
        self.foreign_payment = None
        self.foreign_land_played = False

    def opponent_card(self, name, owner, colors=(), types=(), zone='library'):
        if owner not in (1, 2, 3):
            raise ValueError('Expected an opponent')
        card = OpponentCard(name, owner, frozenset(colors), frozenset(types), zone)
        self.opponent_cards.append(card)
        return card

    def opponent_move(self, card, zone):
        if card not in self.opponent_cards:
            raise ValueError('Unknown opponent card')
        old = card.zone
        if old == 'exile' and zone != 'exile':
            self.opponent_cast_permissions.pop(card, None)
        if zone == 'graveyard' and card.zone != 'graveyard' and self.has_card('Dauthi Voidwalker'):
            card.zone, card.void = 'exile', True
        else:
            card.zone = zone
            if zone != 'exile':
                card.void = False
        self.note('opponent_zone', card=card.name, owner=card.owner, zone=card.zone, void=card.void)
        return card.zone

    def opponent_search(self, seat, choices, chooser=None):
        # A search is an explicit action, even if it finds nothing.
        choices = [c for c in choices if c.owner == seat and c.zone == 'library']
        controller = 0 if self.has_card('Opposition Agent') and seat != 0 else seat
        if chooser is None:
            chosen = choices[0] if choices else None
        else:
            chosen = chooser(controller, choices)
        if chosen is not None and chosen not in choices:
            raise ValueError('Illegal search result')
        with self.event_batch():
            if chosen:
                self.opponent_move(chosen, 'exile' if controller == 0 else 'hand')
                if controller == 0:
                    self.opponent_cast_permissions[chosen] = 'persistent'
            self.note('opponent_search', player=seat, controller=controller,
                      card=chosen.name if chosen else None)
            if seat != 0:
                for source in self.permanents_named('Archivist of Oghma'):
                    for _ in range(self.trigger_count(source)):
                        self.push('Archivist of Oghma',
                                  lambda: (self.draw('Archivist of Oghma'), self.gain_life(1)))
        return chosen

    def play_opponent_exile(self, card):
        """Play a supported exiled card through the ordinary pilot path."""
        permission = self.opponent_cast_permissions.get(card)
        if not permission or card.zone != 'exile' or card.name not in self.carddata:
            return False
        data = self.carddata[card.name]
        typ = data['type_line'].split(' // ')[0]
        sorcery_timing = self.active == 0 and self.phase == 'main' and not self.spell_stack
        if 'Land' in typ:
            if not sorcery_timing or permission == 'turn' or self.foreign_land_played:
                return False
        elif 'Instant' not in typ and 'Flash' not in data.get('keywords', ()) and not sorcery_timing:
            return False
        from .review_adapter import records
        key = card.name + '#' + str(9000 + self.opponent_cards.index(card))
        if key not in self.cards:
            record = records(self.carddata, [card.name])[card.name + '#1']
            self.cards[key] = record
        self.foreign_keys[key] = card
        self.foreign_payment = permission
        try:
            if 'Land' in typ:
                ok = self.land_play(key)
            else:
                self.exiled_playable.append(key)
                ok = self.cast_action(key)
                if key in self.exiled_playable:
                    self.exiled_playable.remove(key)
            zone = self.zones.locations.get(key)
            if ok or zone in ('stack', 'graveyard', 'battlefield'):
                self.opponent_move(card, zone if zone in ('battlefield', 'graveyard', 'stack') else 'exile')
                self.opponent_cast_permissions.pop(card, None)
                if ok and 'Land' in typ:
                    self.foreign_land_played = True
            return ok
        finally:
            self.foreign_payment = None

    def bind_opponent_permanent(self, card, piece):
        if card not in self.opponent_cards or card.zone != 'battlefield' or self.owner(piece) != card.owner:
            raise ValueError('Invalid permanent binding')
        piece.opponent_card = card

    def opponent_response_target(self, card, name):
        if card.zone not in ('stack', 'battlefield'):
            return False
        if card.zone == 'battlefield':
            piece = next((p for p in self.pieces() if getattr(p, 'opponent_card', None) is card), None)
            if piece is None or not self.legal(piece, 'target', 0):
                return False
        if name == 'Pyroblast':
            return True
        return name == 'Red Elemental Blast' and 'U' in card.colors

    def resolve_opponent_blast(self, card):
        if 'U' not in card.colors:
            return
        if card.zone == 'stack':
            self.opponent_move(card, 'graveyard')
        elif card.zone == 'battlefield':
            piece = next((p for p in self.pieces() if getattr(p, 'opponent_card', None) is card), None)
            if piece is not None:
                self.remove(piece, 'destroy', 'blast', 0)

    def opponent_hit_exile(self, source, seat, card):
        if self.name(source) != 'Ragavan, Nimble Pilferer' or self.owner(source) != 0:
            return False
        self.treasure()
        if card is None:
            return True
        if card.owner != seat or card.zone != 'library':
            raise ValueError('Invalid top card')
        self.opponent_move(card, 'exile')
        self.opponent_cast_permissions[card] = 'turn'
        return True

    def activate_voidwalker(self, source, card):
        if (self.name(source) != 'Dauthi Voidwalker' or self.owner(source) != 0
                or source.tapped or not self.ready(source) or card not in self.opponent_cards
                or card.zone != 'exile' or not card.void):
            return False
        source.tapped = True
        if not self.remove(source, 'sacrifice', 'Dauthi Voidwalker', 0):
            return False
        self.opponent_cast_permissions[card] = 'free_turn'
        return True

    def expire_opponent_permissions(self):
        for card, permission in list(self.opponent_cast_permissions.items()):
            if permission != 'persistent' or card.zone != 'exile':
                del self.opponent_cast_permissions[card]

    def cast_opponent_spell(self, card, effect):
        if card not in self.opponent_cards or card.zone != 'hand':
            return False
        if getattr(self, 'ranger_lock', False) and 'Creature' not in card.types and 'creature' not in card.types:
            return False
        if self.active == 0 and (self.has_card('Myrel, Shield of Argive')
                                 or self.has_card('Voice of Victory')):
            return False
        self.opponent_move(card, 'stack')
        previous = self.opponent_spell
        self.opponent_spell = card
        try:
            with self.stack_frame(card.name, card.owner):
                for name in ('Red Elemental Blast', 'Pyroblast'):
                    if card not in self.spell_candidates(name):
                        continue
                    key = next((k for k in self.hand if self.cards[k]['name'] == name), None)
                    if key and self.cast_action(key, target=card):
                        break
                if card.zone != 'stack':
                    return False
                effect()
                self.opponent_move(card, 'graveyard')
                return True
        finally:
            self.opponent_spell = previous
