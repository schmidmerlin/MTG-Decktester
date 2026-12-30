"""Observe Zurgo decisions without changing pilot choices or game rules."""
from collections import Counter
from .sideboard_rules import SideboardB4, BLUE_COUNTERS

BLASTS = ('Pyroblast', 'Red Elemental Blast')
MAIN = ('Deflecting Swat', 'Untimely Malfunction', 'Mardu Siegebreaker',
        'Yawgmoth, Thran Physician', 'Sephiroth', 'Pitiless Plunderer', 'Isshin, Two Heavens as One')
EXTRA = ('Blade Historian', 'Ophiomancer', "Dawn's Truce", 'Redirect Lightning')
WATCH = BLASTS + MAIN + EXTRA


class WindowPilot(SideboardB4):
    def __init__(self, *args, **kwargs):
        self.observations = Counter()
        self.examples = {}
        super().__init__(*args, **kwargs)

    def record_window(self, card, event, **context):
        if card not in WATCH:
            return
        self.observations[card, event] += 1
        key = card + ':' + event
        if key not in self.examples:
            self.examples[key] = dict(round=getattr(self, 'round', 0),
                turn=self.players[0].turns, phase=getattr(self, 'phase', ''), **context)

    def held_names(self):
        return {self.cards[k]['name'] for k in self.hand} & set(WATCH)

    def note(self, event, **kw):
        name = kw.get('card')
        if isinstance(name, str):
            name = name.rsplit('#', 1)[0]
            if event in ('access', 'cast', 'resolution'):
                self.record_window(name, event, success=kw.get('success'))
        if event == 'trigger_resolved':
            label = kw.get('ability')
            if label in WATCH:
                self.record_window(label, 'trigger_resolved')
        return super().note(event, **kw)

    def observe_main_choice(self, options, selected):
        offered = {self.cards[o[1]]['name'] for o in options}
        choice = self.cards[selected[1]]['name'] if selected else None
        for n in self.held_names():
            self.record_window(n, 'main_held')
            if n in offered:
                self.record_window(n, 'main_offered')
                if n != choice:
                    self.record_window(n, 'main_passed', chosen=choice)
        return super().observe_main_choice(options, selected) if hasattr(super(), 'observe_main_choice') else None

    def cast_opponent_spell(self, card, effect):
        held = self.held_names() & set(BLASTS)
        for n in held:
            self.record_window(n, 'opponent_spell_window', spell=card.name,
                colors=sorted(card.colors), zone=card.zone)
            if self.opponent_response_target(card, n):
                self.record_window(n, 'legal_spell_target', spell=card.name)
                cost = self.card_cost(n)
                if self.mana_plan(cost) is not None:
                    self.record_window(n, 'legal_and_mana', spell=card.name)
        result = super().cast_opponent_spell(card, effect)
        for n in held:
            if card.zone != 'stack' and not result:
                self.record_window(n, 'spell_stopped', spell=card.name)
        return result

    def respond_to_abstract_counter(self, caster):
        name = getattr(self, 'last_counter_name', None)
        if caster == 0 and name in BLUE_COUNTERS:
            for n in self.held_names() & set(BLASTS):
                affordable = self.mana_plan(self.card_cost(n)) is not None
                self.record_window(n, 'blue_counter_affordable' if affordable else
                    'blue_counter_no_mana', spell=name)
        return super().respond_to_abstract_counter(caster)

    def counter_development(self, i, kind):
        result = super().counter_development(i, kind)
        if i == 0:
            for n in self.held_names() & set(BLASTS):
                if getattr(self, 'last_counter_name', None) in BLUE_COUNTERS and result:
                    self.record_window(n, 'blue_counter_not_stopped',
                        spell=self.last_counter_name, kind=kind)
        return result

    def targeted(self, i, x, mode='exile'):
        if i and self.owner(x) == 0:
            for n in self.held_names() & {'Deflecting Swat', 'Untimely Malfunction'}:
                self.record_window(n, 'targeted_own', target=self.name(x), mode=mode,
                                   value=self.value(x), commander=x.commander)
        return super().targeted(i, x, mode)

    def before_blockers(self, i, attacks):
        if i == 0 and 'Untimely Malfunction' in self.held_names():
            legal = [self.name(b) or b.kind for b in self.units() if not b.tapped
                and self.legal(b, 'exile', 0) and any(self.owner(b) == j
                and self.can_block(a, b) for a, j in attacks if self.owner(a) == 0)]
            self.record_window('Untimely Malfunction', 'block_window', blockers=legal[:5])
            if legal:
                self.record_window('Untimely Malfunction', 'legal_blocker_window')
        return super().before_blockers(i, attacks)

    def link_creature(self, source):
        result = super().link_creature(source)
        key = self.exiled_links.get(source.uid)
        self.record_window('Mardu Siegebreaker', 'link_attempt',
            linked=key, zone=self.zones.locations.get(key))
        if key:
            self.record_window('Mardu Siegebreaker', 'linked', linked=key)
        return result

    def copy_token(self, original, **kw):
        linked = any(original is x for x in self.exile_snapshots.values())
        result = super().copy_token(original, **kw)
        if linked:
            self.record_window('Mardu Siegebreaker', 'copies', original=self.name(original))
        return result

    def sacrifice_for_cost(self, victim, reason):
        if reason in ('Yawgmoth', 'Sephiroth'):
            self.record_window('Yawgmoth, Thran Physician' if reason == 'Yawgmoth' else
                'Sephiroth', 'sacrifice', victim=self.name(victim), token=victim.token,
                attacking=victim.uid in self.attacking)
        return super().sacrifice_for_cost(victim, reason)
