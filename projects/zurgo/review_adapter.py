"""Incremental Zurgo diagnostic adapter on the existing Python Lab table.

Full-deck execution is deliberately guarded by the review coverage check.
"""
import json
import re
from pathlib import Path
from .playable_adapter import Pilot, b3, b4, run_table
from .review_rules import ZurgoRules
from .review_mana import BASE, FETCH, MODAL, ROCKS

HERE = Path(__file__).parent
SPELLS = {'Swords to Plowshares': 'exile', 'Path to Exile': 'exile',
          'Anguished Unmaking': 'exile', 'Dire Tactics': 'exile'}
SUPPORTED = frozenset(ROCKS) | frozenset({
    'Zurgo Stormrender', 'Stadium Headliner', 'Voice of Victory',
    'Isshin, Two Heavens as One', 'Delney, Streetwise Lookout',
    'Mondrak, Glory Dominus', 'Purphoros, God of the Forge',
    'General Kreat, the Boltbringer', 'Elas il-Kor, Sadistic Pilgrim',
    'Pitiless Plunderer', 'Mayhem Devil', 'Adeline, Resplendent Cathar',
    'Ainok Strike Leader', 'Anim Pakal, Thousandth Moon',
    'Arabella, Abandoned Doll', "Goblin Bombardment", "Ashnod's Altar",
    'Phyrexian Altar', 'Viscera Seer', 'Warren Soultrader',
    'Reconnaissance', 'Dolmen Gate', 'Rising of the Day', "Warleader's Call",
    'Lightning Greaves', 'Windcrag Siege', 'Belladonna Took',
    'Myrel, Shield of Argive', 'Reflecting Pool',
}) | frozenset(SPELLS) | frozenset(BASE) | frozenset(FETCH) | frozenset(MODAL)


def submitted():
    from .validate_deck import validate
    zones = validate()
    data = json.loads((HERE / 'cards.json').read_text())
    return data, zones


def kind(name, card):
    if name in MODAL or 'Land' in card['type_line'].split(' // ')[0]:
        return 'land'
    if name in ROCKS:
        return 'ramp'
    if name in SPELLS:
        return 'spell'
    if 'Creature' in card['type_line'].split(' // ')[0]:
        return 'unit'
    return 'engine'


def records(data, names):
    counts = {}
    out = {}
    for name in names:
        counts[name] = counts.get(name, 0) + 1
        card = data[name]
        out[f'{name}#{counts[name]}'] = dict(
            name=name, kind=kind(name, card), cost=int(card.get('cmc', 0)))
    return out


def check_supported(names):
    missing = sorted(set(names) - SUPPORTED)
    if missing:
        raise ValueError('Unsupported Zurgo cards: ' + ', '.join(missing))


class ReviewedPilot(ZurgoRules, Pilot):
    def prepare_review(self, data, names):
        check_supported(names)
        self.carddata = data
        self.floating = []
        self.attacking = {}
        self.belladonna_counts = {}
        self.opponent_land_colors = set()
        self.prepare(records(data, names))

    def create_card(self, key):
        n = key.rsplit('#', 1)[0]
        c = self.carddata[n]
        typ = c['type_line']
        if 'Creature' in typ:
            traits = [s.lower() for s in c.get('keywords', [])
                      if s.lower() in ('flying', 'haste', 'vigilance', 'lifelink',
                                       'deathtouch', 'indestructible', 'menace',
                                       'first strike', 'double strike')]
            traits = [{'first strike': 'first', 'double strike': 'double'}.get(t, t)
                      for t in traits]
            traits += [{'W': 'white', 'B': 'black', 'R': 'red'}[col]
                       for col in sorted(set(c.get('colors', ())) & set('WBR'))]
            x = self.add(0, 'unit', int(c.get('power') if c.get('power') != '*' else 0),
                         int(c.get('toughness') or 0), traits, commander=key == self.cmd)
        else:
            x = self.add(0, 'mana_rock' if n in ROCKS else 'gear' if n == 'Lightning Greaves' else 'engine')
            if n in ROCKS:
                self.players[0].rocks += 1
        self.ids[x.uid] = key
        if n == 'Windcrag Siege':
            x.mode = 'Mardu'
        x.subtypes = set(typ.split(' — ')[-1].split()) if ' — ' in typ else set()
        x.card_types = {t.lower() for t in ('Creature', 'Artifact', 'Enchantment')
                        if t in typ}
        self.refresh_board()
        self.entered(x)
        return x

    def refresh_board(self):
        for x in self.players[0].board:
            if self.name(x) == 'Purphoros, God of the Forge':
                devotion = sum((self.carddata.get(self.name(p), {}).get('mana_cost') or '').count('{R}')
                               for p in self.players[0].board if not p.phased)
                x.kind = 'unit' if devotion >= 5 else 'engine'
        for x in self.units(0):
            n = self.name(x)
            c = self.carddata.get(n, {})
            power, tough = x.base_power, x.base_tough
            if n == 'Adeline, Resplendent Cathar':
                power = len(self.units(0))
            counters = getattr(x, 'plus_counters', 0)
            call = len(self.permanents_named("Warleader's Call"))
            power += counters + call
            tough += counters + call
            traits = list(x.base_traits)
            if any(g.attached_to == x.uid for g in self.permanents_named('Lightning Greaves')):
                traits.extend(('haste', 'shroud'))
            if self.has_card('Rising of the Day'):
                if 'Legendary' in c.get('type_line', ''):
                    power += 1
                traits.append('haste')
            x.power, x.tough = power, tough
            x.traits = tuple(dict.fromkeys(traits))
        self.sync_mana()

    def combat(self, i):
        try:
            result = super().combat(i)
            if i == 0 and self.winner is None:
                self.end_combat()
            return result
        finally:
            if i == 0:
                self.attacking.clear()

    def end_combat(self):
        # This window follows damage and precedes the end step.
        for x in list(self.units(0)):
            if x.uid not in self.attacking or not x.token or not getattr(x, 'delayed', False):
                continue
            outlets = [o for o in self.players[0].board if self.name(o) in
                       ("Goblin Bombardment", "Ashnod's Altar", 'Phyrexian Altar',
                        'Viscera Seer', 'Warren Soultrader') and not o.phased]
            if outlets and self.has_card('Zurgo Stormrender'):
                self.sacrifice(outlets[0], x)
        if self.has_card('Reconnaissance'):
            for x in self.units(0):
                if x.uid in self.attacking and 'shroud' not in x.traits:
                    self.attacking.pop(x.uid)
                    x.tapped = False
                    self.note('reconnaissance', target=x.uid)

    def importance(self, x, i):
        # B4's plans describe opponents only. The pilot has no hidden plan.
        if i == 0:
            return self.value(x) + getattr(x, 'priority', 0)
        parent = getattr(super(), 'importance', None)
        return parent(x, i) if parent else self.value(x)

    def spell_target(self, name):
        if name not in SPELLS:
            return None
        mode = SPELLS[name]
        candidates = [x for x in self.pieces() if self.owner(x) != 0
                      and (x.kind == 'unit' or name == 'Anguished Unmaking')
                      and self.legal(x, mode, 0)]
        return self.choose_target(0, candidates) if candidates else None

    def resolve_removal(self, name, target):
        if target is None or self.owner(target) is None:
            return
        owner = self.owner(target)
        power, toughness = target.power, target.tough
        if not self.targeted(0, target, SPELLS[name]):
            return
        if name == 'Swords to Plowshares':
            self.players[owner].life += power
        elif name == 'Path to Exile':
            # The opponent model represents the optional basic as a land.
            self.players[owner].lands += 1
            self.note('opponent_basic', player=owner, source=name, tapped=True)
        elif name == 'Anguished Unmaking':
            self.players[0].life -= 3
        elif name == 'Dire Tactics':
            human = any('Human' in self.carddata.get(self.name(x), {}).get('type_line', '')
                        or 'Human' in getattr(x, 'subtypes', set()) for x in self.units(0))
            if not human:
                self.players[0].life -= toughness

    # Only abilities requiring this creature to be declared as an attacker.
    # Caesar, Adeline, Karlach and similar "you attack" sources are excluded.
    OWN_ATTACK_PAYOFFS = {
        'Zurgo Stormrender', 'Arabella, Abandoned Doll', 'Myrel, Shield of Argive',
        'Aurelia, the Warleader', 'Hero of Bladehold', 'Hammers of Moradin',
        'Mardu Siegebreaker', 'Redoubled Stormsinger', 'Stadium Headliner',
        'Voice of Victory', 'Venerated Stormsinger', 'Battle Angels of Tyr',
        'Sephiroth, Fabled SOLDIER // Sephiroth, One-Winged Angel',
    }

    def greaves_attack_priority(self, x, gear):
        if self.active != 0 or getattr(self, 'phase', 'main') != 'main' or x.tapped:
            return 0
        if x.entered < self.players[0].turns:
            return 0
        if gear.attached_to == x.uid:
            # Ignore haste granted by this equipment when considering a move.
            haste = ('haste' in x.base_traits
                     or 'haste' in self.temp_traits.get(x.uid, ())
                     or 'haste' in self.long_traits.get(x.uid, ())
                     or self.has_card('Rising of the Day'))
        else:
            haste = 'haste' in x.traits
        if haste:
            return 0
        name = self.name(x)
        if (name in self.OWN_ATTACK_PAYOFFS
                or 'firebending' in getattr(x, 'subtypes', ())
                or name == 'Ainok Strike Leader' and not any(
                    u.commander and self.ready(u) for u in self.units(0))
                or name == 'General Kreat, the Boltbringer'
                and 'Goblin' in getattr(x, 'subtypes', ())):
            return 2
        # A "you attack" trigger also needs an attacker. Haste can enable it
        # when no other creature can currently be declared.
        if name in ("Caesar, Legion's Emperor", 'Adeline, Resplendent Cathar',
                    'Karlach, Fury of Avernus', 'Anim Pakal, Thousandth Moon'):
            if not any(u is not x and self.ready(u) for u in self.units(0)):
                return 1
        return 0

    def equip_greaves(self):
        for gear in self.permanents_named('Lightning Greaves'):
            targets = [x for x in self.units(0) if x.uid != gear.attached_to
                       and 'shroud' not in x.traits]
            if not targets:
                continue
            current = next((x for x in self.units(0) if x.uid == gear.attached_to), None)
            def score(x):
                return (self.greaves_attack_priority(x, gear), x.commander, self.value(x))
            target = max(targets, key=score)
            if current and score(current) >= score(target):
                continue
            if current:
                self.refresh_equipped(current)
            gear.attached_to = target.uid
            self.refresh_board()
            self.note('equip', player=0, gear=gear.uid, target=target.uid)

    def cast_card(self, k):
        n = self.cards[k]['name']
        p = self.players[0]
        if k != self.cmd and k not in self.hand:
            raise ValueError('Card not in hand')
        if k == self.cmd and any(x.commander for x in self.units(0)):
            return False
        target = self.spell_target(n) if n in SPELLS else None
        if n in SPELLS and target is None:
            return False
        cost = self.carddata[n].get('mana_cost') or ''
        tax = 2 * p.cmd_casts if k == self.cmd else 0
        if not self.pay_mana(cost, tax, 'cast:' + n):
            return False
        if k == self.cmd:
            p.cmd_casts += 1
        else:
            self.hand.remove(k)
        self.note('cast', card=k, cost=cost, tax=tax)
        countered = self.counter_development(0, 'commander' if k == self.cmd else self.cards[k]['kind'])
        self.note('resolution', card=k, success=not countered)
        if not countered:
            if n in SPELLS:
                self.resolve_removal(n, target)
            else:
                self.create_card(k)
        return not countered

    def own_turn(self):
        self.active = 0
        self.phase = 'main'
        p = self.players[0]
        p.turns += 1
        self.belladonna_counts.clear()
        self.floating.clear()
        for x in p.board:
            x.tapped = False
            x.phased = False
        self.sync_mana()
        self.draw('turn')
        if not p.alive:
            return
        lands = [k for k in self.hand if self.cards[k]['kind'] == 'land']
        if lands:
            have = {c for x in self.lands() for c in self.land_mana(x)}
            wanted = {c for k in self.hand if k not in lands
                      for c in self.carddata[self.cards[k]['name']].get('mana_cost', '') if c in 'WBR'}
            k = max(lands, key=lambda k: (len(set(BASE.get(self.land_face(self.cards[k]['name']), '')) &
                                             (wanted - have)),
                                          self.cards[k]['name'] not in FETCH))
            if self.land_play(k):
                self.hand.remove(k)
        while p.alive and self.winner is None:
            commander = not any(x.commander for x in self.units(0))
            options = []
            for k in self.hand + ([self.cmd] if commander else []):
                c = self.cards[k]
                if c['kind'] == 'land':
                    continue
                n = c['name']
                if n in SPELLS and self.spell_target(n) is None:
                    continue
                cost = self.carddata[n].get('mana_cost') or ''
                tax = 2 * p.cmd_casts if k == self.cmd else 0
                if self.mana_plan(cost, tax) is not None:
                    score = (12 if n in ROCKS and p.turns < 4 else
                             10 if k == self.cmd else
                             9 if n in ('Mondrak, Glory Dominus', 'Isshin, Two Heavens as One',
                                        'Rising of the Day', "Warleader's Call") else
                             7 if c['kind'] == 'engine' else 4 + c['cost'] / 4)
                    options.append((score, k, cost, tax))
            if not options:
                break
            _, k, cost, tax = max(options)
            self.cast_card(k)
        self.equip_greaves()
        self.floating.clear()
        self.sync_mana()
        if p.alive and self.winner is None:
            self.phase = 'combat'
            self.combat(0)
        self.phase = 'end'
        self.floating.clear()
        for x in list(self.units(0)):
            if getattr(x, 'delayed', False):
                self.remove(x, 'sacrifice', 'mobilize_end_step', 0)
        self.refresh_board()
        self.check()


class ReviewB3(ReviewedPilot, b3.Table):
    pass


class ReviewB4(ReviewedPilot, b4.High):
    pass


def diagnostic_game(bracket, seed, names, *, limit=30):
    """Run an explicitly supplied diagnostic list, never silently omit cards."""
    data, _ = submitted()
    check_supported(names)
    if len(names) != 100 or names[0] != 'Zurgo Stormrender':
        raise ValueError('Expected commander and 99 diagnostic slots')
    if bracket == 'B3':
        cfg = b3.calibrated()
        pod = b3.sample_profiles(seed, cfg)[1:]
        cls = ReviewB3
    elif bracket == 'B4':
        cfg = b4.High.default_config()
        pod = [b4.plan(seed, i)['kind'] for i in range(3)]
        cls = ReviewB4
    else:
        raise ValueError(bracket)
    cfg.limit = limit
    table = cls(['pilot', *pod], seed, cfg)
    if bracket == 'B4':
        table.setup()
    table.prepare_review(data, names)
    return run_table(table, bracket, limit=limit, fixture='explicit-review-diagnostic')


def submitted_preflight():
    _, zones = submitted()
    check_supported(zones['Commander'] + zones['Maindeck'])
    raise ValueError('Full rules and pilot validation still required')


def evidence_summary(result):
    from collections import Counter
    events = result['events']
    selected = ('fetch', 'cast', 'zurgo_trigger', 'zurgo_effect', 'answer',
                'opponent_spell', 'response_window', 'equip', 'reconnaissance',
                'combo_attempt', 'win')
    examples = {kind: next(e for e in events if e['event'] == kind)
                for kind in selected if any(e['event'] == kind for e in events)}
    return {k: v for k, v in result.items() if k != 'events'} | {
        'event_counts': dict(sorted(Counter(e['event'] for e in events).items())),
        'first_examples': examples}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Run one Zurgo review diagnostic game')
    parser.add_argument('bracket', choices=('B3', 'B4'))
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--events', action='store_true', help='Include the full event log')
    args = parser.parse_args()
    names = json.loads((HERE / 'review_fixture.json').read_text())['names']
    result = diagnostic_game(args.bracket, args.seed, names)
    output = result if args.events else evidence_summary(result)
    with args.out.open('x', encoding='utf8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({k: result[k] for k in ('seed', 'outcome', 'round', 'reason')}))
