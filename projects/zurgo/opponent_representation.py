"""Bind the existing abstract opponent actions to targetable Zurgo objects.

Names on abstract permanents are role proxies. Their numerical effects remain
those of the Lab; this is not a second implementation of opponent decks.
"""
import random

# Blue is possible only within the corresponding Lab profile's colour identity.
BLUE_PROFILES = {'control_combo', 'artifacts', 'spells', 'control'}
BLUE_SPELLS = {
    'Counterspell', 'Arcane Denial', 'Negate', 'Mana Drain',
    'An Offer You Can’t Refuse', 'Dovin’s Veto', 'Pongify',
    'Reality Shift', 'Resculpt', 'Evacuation', 'Supreme Verdict', 'Shore Up',
}
BLUE_WHITE = {'Dovin’s Veto', 'Supreme Verdict'}


class OpponentRepresentation:
    # Resolve entry triggers only after the represented permanent has its
    # final types. AbilityRules also supports pilots without this adapter.
    defer_opponent_entry = True

    def add(self, i, kind, power=0, tough=0, traits=(), commander=False, token=False):
        x = self.add_represented(i, kind, power, tough, traits, commander, token)
        if i and hasattr(self, 'pending') and hasattr(self, 'ids'):
            self.opponent_entered(x, i)
        return x

    def add_represented(self, i, kind, power=0, tough=0, traits=(), commander=False, token=False):
        x = super().add(i, kind, power, tough, traits, commander, token)
        if not i or not hasattr(self, 'opponent_cards') or kind == 'land':
            return x
        profile = self.players[i].archetype
        rng = random.Random(self.seed * 1000003 + x.uid * 197 + i * 37)
        colors = set()
        for trait, symbol in (('white','W'),('blue','U'),('black','B'),
                              ('red','R'),('green','G')):
            if trait in x.traits:
                colors.add(symbol)
        name = None
        # Give a share of existing draw-engine slots a recognizable blue
        # enchantment identity. No additional engine or resources are added.
        if (profile in BLUE_PROFILES and kind == 'engine' and not token
                and not colors and rng.random() < .55):
            name = rng.choice(('Rhystic Study', 'Mystic Remora'))
            colors = {'U'}
            x.card_types = {'enchantment'}
        elif (profile in BLUE_PROFILES and kind == 'part' and not token
                and rng.random() < .25):
            name = 'Intruder Alarm'
            colors = {'U'}
            x.card_types = {'enchantment'}
        elif ('U' in colors and kind == 'unit' and not commander and not token):
            name = rng.choice(('Consecrated Sphinx', 'Displacer Kitten',
                               'Hullbreaker Horror'))
        elif (profile in BLUE_PROFILES and not colors and not commander
              and not token and rng.random() < .04):
            colors = {'U'}
            name = 'Generic blue ' + kind.replace('_', ' ')
        if 'U' in colors and 'blue' not in x.traits:
            x.traits += ('blue',)
            x.base_traits += ('blue',)
        if not colors and profile not in BLUE_PROFILES:
            # Unknown colour is not evidence of blue.
            colors = set()
        types = tuple(sorted(t.capitalize() for t in x.card_types))
        if not types:
            return x
        card = self.opponent_card(name or ('Abstract ' + kind), i,
                                  colors=colors, types=types, zone='battlefield')
        self.bind_opponent_permanent(card, x)
        return x

    def named_opponent_action(self, seat, spell, kind, *, respond=False):
        """Represent an already paid action on the stack before its effect."""
        name = spell.name
        colors = set()
        # The Lab's named answer pool determines the colour, not the action kind.
        from profile_answers import WHITE, BLUE, GREEN, RED, BLACK, WIPES, PROTECTION, COUNTERS
        pools = {'W': WHITE + WIPES['W'], 'U': BLUE + WIPES['U'],
                 'B': BLACK + WIPES['B'], 'R': RED + WIPES['R'],
                 'G': GREEN + WIPES['G']}
        for color, entries in pools.items():
            if any(s.name == name for s in entries):
                colors.add(color)
        if any(s.name == name for s in COUNTERS):
            colors.add('U')
        if name == 'Anguished Unmaking':
            colors.add('W')
        if name == 'Farewell':
            colors.add('W')
        if name in BLUE_WHITE:
            colors.update(('U','W'))
        for color, s in PROTECTION.items():
            if s.name == name:
                colors.add(color)
        card = self.opponent_card(name, seat, colors=colors,
                                  types=('Sorcery',) if spell.speed in ('sorcery', 'uncounterable')
                                  else ('Instant',), zone='hand')
        if respond and 'U' in colors and name != 'Supreme Verdict':
            result = self.cast_opponent_spell(card, lambda: None)
            # False means the blast stopped the original spell.
            return result
        self.opponent_move(card, 'stack')
        self.opponent_move(card, 'graveyard')
        return True
