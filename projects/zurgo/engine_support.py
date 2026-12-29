"""Zurgo inputs and land integration for the existing Python game state.

Activation is explicit and process-local. The full pilot is still subject to
preflight; importing this module does not change another deck's engine.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'baseline_v06/engine'


def activate():
    if str(ENGINE) not in sys.path:
        sys.path.insert(0, str(ENGINE))
    import common
    import sim
    from conditional_land_rules import BASE, FETCH
    from validate_deck import load_deck
    cards, _ = load_deck()
    # Normalize modal and transform fronts. The full face records are retained.
    common.cards.update(cards)
    for name, card in cards.items():
        if card.get('card_faces'):
            common.cards[card['card_faces'][0]['name']] = card
    for fn in (common.typ, common.mv, common.front, common.cost, common.oracle):
        fn.cache_clear()
    sim.LANDS.update(BASE)
    sim.LANDS.update({'Exotic Orchard': 'pool', 'Reflecting Pool': 'pool'})
    sim.FETCH.update(FETCH)
    sim.MDFC.update({'Fell the Profane': 'B', 'Malakir Rebirth': 'B'})
    sim.BASICS.add('Swamp')
    return sim


def land_context(game, exclude=None):
    from conditional_land_rules import LandContext, mana_options
    lands = tuple(p['n'] for p in game.board if p['land'] and p is not exclude)
    legendary = any(p['cre'] and not p['token'] and 'Legendary' in
                    game.card_type(p['n']) for p in game.board)
    opponents = sum(h > 0 for h in game.hp)
    # Opponent land colours must be supplied by the table model.
    opponent_colors = frozenset(getattr(game, 'opponent_land_colors', ()))
    colors = set()
    for n in lands:
        if n != 'Reflecting Pool':
            ctx = LandContext(lands, opponents, legendary, opponent_colors)
            colors.update(mana_options(n, ctx))
    return LandContext(lands, opponents, legendary, opponent_colors, frozenset(colors))


def land_game_class():
    sim = activate()
    from conditional_land_rules import entry, mana_options, fetch_targets, FETCH
    from common import typ, colors

    class LandGame(sim.Game):
        """Land-aware base for the deck pilot. Spell effects are not installed."""
        def __init__(self, *args, **kwargs):
            self.drawns = set()
            self.life = 40
            super().__init__(*args, **kwargs)

        def card_type(self, n):
            return typ(n)

        def staticcols(self, n):
            if n in sim.MDFC:
                return set(sim.MDFC[n])
            if n in FETCH:
                return set().union(*(mana_options(t, land_context(self))
                                     for t in fetch_targets(n, self.lib))) & set('WBR')
            if n in sim.LANDS:
                return set(mana_options(n, land_context(self))) & set('WBR')
            return set()

        def land_options(self, p, forcard=None):
            n = p['n']
            if n in sim.MDFC:
                n = {'Fell the Profane': 'Fell Mire',
                     'Malakir Rebirth': 'Malakir Mire'}[n]
            ctx = land_context(self, p)
            if n == 'Reflecting Pool':
                # Other lands can themselves be Reflecting Pool only in
                # non-singleton formats. Avoid recursive pool evaluation.
                return sorted(ctx.other_land_mana), ''
            return sorted(mana_options(n, ctx)), ''

        def fetch(self, n):
            targets = fetch_targets(n, self.lib)
            if not targets or self.life <= 1:
                return
            self.life -= 1
            # Only public hand and battlefield information informs selection.
            wanted = set(c for x in self.hand if not sim.land(x) for c in sim.spellcols(x))
            existing = set().union(*(self.staticcols(p['n']) for p in self.board if p['land']))
            target = max(sorted(targets), key=lambda x: (
                len(set(colors(x)) & wanted - existing), len(set(colors(x)) - existing),
                x not in {'Savai Triome', 'Shadowy Backstreet'}))
            self.lib.remove(target)
            self.r.shuffle(self.lib)
            self.playland(target)

        def playland(self, n):
            if n in FETCH:
                self.fetch(n)
                return
            face = {'Fell the Profane': 'Fell Mire',
                    'Malakir Rebirth': 'Malakir Mire'}.get(n, n)
            ctx = land_context(self)
            # Shock and MDFC payments are optional and must actually be paid.
            cost = 3 if face == 'Fell Mire' else 2 if face in {
                'Blood Crypt', 'Godless Shrine', 'Sacred Foundry'} else 0
            pay = bool(cost and self.life > cost + 5)
            tapped, life = entry(face, ctx, pay_life=pay)
            self.life -= life
            p = self.addperm(n, tapped=tapped)
            p.update(land=True, cre=False, human=False)

    return LandGame
