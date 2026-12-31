"""Zurgo B4 exploratory support for Tithe and Breach."""
from .run_land_shortlist import SafePilot


class GcPilot(SafePilot):
    def tutor_score(self, key, tutor):
        """Rank legal targets against current resources and board needs."""
        name = self.cards[key]['name']
        record = self.cards[key]
        typ = self.carddata[name]['type_line'].split(' // ')[0]
        board = self.pieces(0)
        present = {self.name(x) for x in board}
        hand = {self.cards[k]['name'] for k in self.hand}
        units = self.units(0)
        tokens = sum(bool(x.token) for x in units)
        ready = sum(self.ready(x) for x in units)
        lands = len(self.lands())
        top = tutor in ('Vampiric Tutor', 'Enlightened Tutor')
        cost = self.card_cost(name)
        score = 0.0
        if record['kind'] == 'land':
            # A top-deck tutor normally cannot make the current land drop.
            return (12 if lands < 3 and not any(self.cards[k]['kind'] == 'land'
                    for k in self.hand) else -5) - (5 if top else 0)
        if name in hand or name in present:
            score -= 8
        affordable = self.mana_plan(cost) is not None
        score += 2 if affordable and not top else 0
        if record['cost'] > max(lands + 1, self.players[0].mana + 1):
            score -= 4
        ramp = {'Sol Ring', 'Arcane Signet', 'Talisman of Conviction',
                'Talisman of Hierarchy', "Jeska's Will", 'Smothering Tithe', 'Dark Ritual'}
        draw = {'Skullclamp', 'Esper Sentinel', 'The One Ring', "Bolas's Citadel",
                'Charismatic Conqueror'}
        payoffs = {'Purphoros, God of the Forge', "Warleader's Call",
                   'Marionette Apprentice', 'Blood Artist', 'Elas il-Kor, Sadistic Pilgrim'}
        protection = {"Teferi's Protection", 'Flawless Maneuver', 'Flare of Fortitude',
                      'Deflecting Swat', 'Dawn\'s Truce'}
        combat = {'Isshin, Two Heavens as One', 'Blade Historian', 'Aurelia, the Warleader',
                  'Karlach, Fury of Avernus', 'Windcrag Siege', 'Mondrak, Glory Dominus'}
        outlets = {'Viscera Seer', 'Carrion Feeder', 'Phyrexian Altar', 'Warren Soultrader'}
        if name in ramp:
            score += 6 if lands < 4 and not present & ramp else 1
        if name in draw:
            score += 5 if not present & draw and not hand & draw else 1
            if name == 'Skullclamp':
                score += min(3, tokens)
        if name in payoffs:
            score += min(5, tokens + len(units) // 2) + (2 if not present & payoffs else 0)
        if name in protection:
            score += min(7, len(units) + len(present & payoffs)) if len(units) >= 3 else -2
        if name in combat:
            score += min(6, ready + tokens) if len(units) >= 2 else 0
        if name in outlets:
            score += 4 if self.has_card('Zurgo Stormrender') and tokens and not present & outlets else -1
        if name in ('Demonic Tutor', 'Vampiric Tutor'):
            score -= 4
        return score

    def tutor_choice(self, name):
        candidates = self.tutor_candidates(name)
        if not candidates:
            return None
        choice = max(candidates, key=lambda k: (self.tutor_score(k, name), -self.cards[k]['cost'], k))
        self.note('tutor_decision', source=name, card=choice,
                  score=self.tutor_score(choice, name))
        return choice

    def tithe_trigger(self, opponent):
        if opponent not in self.live():
            return
        # Opponents retain two mana for their modeled responses when possible.
        if self.players[opponent].mana >= 4 and self.spend(opponent, 2, 'Smothering Tithe'):
            self.note('tithe_payment', player=opponent)
        else:
            self.treasure()
            self.note('tithe_treasure', player=opponent)

    def tithe_draw(self, opponent, count):
        if opponent == 0 or not hasattr(self, 'ids'):
            return
        with self.event_batch():
            for source in self.permanents_named('Smothering Tithe'):
                for _ in range(count):
                    self.queue_ability(source, 'Smothering Tithe',
                                       lambda i=opponent: self.tithe_trigger(i))

    def start(self, i):
        result = super().start(i)
        if i != 0 and self.winner is None:
            self.tithe_draw(i, 1)
        return result

    def note(self, event, **kw):
        if event == 'draw_resources' and hasattr(self, 'event_depth'):
            with self.event_batch():
                result = super().note(event, **kw)
                self.tithe_draw(kw.get('player'), kw.get('amount', 1))
            return result
        return super().note(event, **kw)

    def breach_fodder(self, key):
        return [k for k, zone in self.zones.locations.items()
                if zone == 'graveyard' and k in self.cards and k != key]

    def pay_spell(self, name, cost, why, x=0):
        key = getattr(self, 'escaping_key', None)
        if key is None:
            return super().pay_spell(name, cost, why, x)
        fodder = self.breach_fodder(key)
        if len(fodder) < 3:
            return False
        if not super().pay_spell(name, cost, why, x):
            return False
        # Prefer lands and low-cost cards as the three other cards.
        fodder.sort(key=lambda k: (self.cards[k]['kind'] != 'land',
                                   self.cards[k]['cost'], k))
        for k in fodder[:3]:
            self.zones.move(k, 'exile')
            self.note('escape_exile', card=k)
        return True

    def play_main(self, allow_land=True):
        result = super().play_main(allow_land)
        # Offer legal graveyard spells after normal development. Re-evaluate
        # the graveyard and available mana after every cast.
        for _ in range(20):
            if self.winner is not None or not self.has_card('Underworld Breach'):
                break
            options = []
            for k, zone in list(self.zones.locations.items()):
                if zone != 'graveyard' or k not in self.cards:
                    continue
                record = self.cards[k]
                name = record['name']
                if record['kind'] == 'land' or len(self.breach_fodder(k)) < 3:
                    continue
                if not self.allow_main_cast(name) or name in self.response_names():
                    continue
                if name in self.removal_names() and not self.choose_spell_target(name):
                    continue
                cost = self.card_cost(name)
                if self.mana_plan(cost) is None or not self.preserves_response(cost):
                    continue
                options.append((record['kind'] == 'engine', record['cost'], k))
            if not options:
                break
            key = max(options)[2]
            self.exiled_playable.append(key)
            self.escaping_key = key
            try:
                success = self.cast_action(key)
            finally:
                self.escaping_key = None
                if key in self.exiled_playable:
                    self.exiled_playable.remove(key)
            if not success:
                break
            self.note('escape_cast', card=key)
        return result

    @staticmethod
    def response_names():
        from .integration_spells import RESPONSES
        return RESPONSES

    @staticmethod
    def removal_names():
        from .integration_spells import REMOVAL
        return REMOVAL

    def finish(self):
        # The Lab calls finish once at each player's end step.
        for source in list(self.permanents_named('Underworld Breach')):
            self.queue_ability(source, 'Underworld Breach',
                               lambda s=source: self.remove(s, 'sacrifice', 'Underworld Breach', 0)
                               if self.owner(s) == 0 else None)
        self.resolve_pending()
        return super().finish()
