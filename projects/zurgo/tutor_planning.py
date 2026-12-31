"""Bounded, visible-information plans for the Zurgo tutor pilot."""
from contextlib import contextmanager

TOP_TUTORS = {'Vampiric Tutor', 'Enlightened Tutor', 'Imperial Seal'}
PLANNED_TUTORS = TOP_TUTORS | {'Demonic Tutor', 'Diabolic Intent', 'Gamble'}


class TutorPlanning:
    @contextmanager
    def projected_mana(self, cost=None, next_turn=False):
        """Temporarily project payments without spending mana or firing events."""
        board = list(self.players[0].board)
        taps = [(p, p.tapped) for p in board]
        floating, mana = self.floating, self.players[0].mana
        try:
            if cost is not None:
                payment = self.mana_plan(cost)
                if payment is None:
                    yield False
                    return
                sources, rest = payment
                for source, _ in sources:
                    source.tapped = True
                self.floating = list(rest)
            if next_turn:
                # No assumed land drop, draw, or surviving Treasure.
                for p in board:
                    p.tapped = self.name(p) == '@Treasure'
                self.floating = []
            self.sync_mana()
            yield True
        finally:
            for p, tapped in taps:
                p.tapped = tapped
            self.floating = floating
            self.players[0].mana = mana

    def tutor_is_on_stack(self, name):
        return any(zone == 'stack' and self.cards.get(k, {}).get('name') == name
                   for k, zone in self.zones.locations.items())

    def planned_tutor(self, tutor):
        from .integration_spells import RESPONSES
        candidates = self.tutor_candidates(tutor)
        if not candidates:
            return None
        paid = self.tutor_is_on_stack(tutor)
        cost = None if paid else self.card_cost(tutor)
        top = tutor in TOP_TUTORS
        if tutor == 'Diabolic Intent' and not paid and not self.units(0):
            return None
        # Rank by the existing strategic policy, then check actual coloured mana
        # after the tutor payment. Limit lookahead to the most relevant targets.
        previous_cache = getattr(self, '_tutor_mana', None)
        self._tutor_mana = {} if previous_cache is None else previous_cache
        try:
            base_scores = {k: self.tutor_score(k, tutor) for k in candidates}
        finally:
            self._tutor_mana = previous_cache
        ranked = sorted(candidates, key=lambda k: (base_scores[k],
                                                   -self.cards[k]['cost'], k), reverse=True)
        scored = []
        with self.projected_mana(cost) as payable:
            if not payable:
                return None
            for key in ranked[:16]:
                name = self.cards[key]['name']
                land = self.cards[key]['kind'] == 'land'
                mana_cost = self.card_cost(name).replace('{X}', '{0}') if not land else ''
                ready = not land and not top and self.mana_plan(mana_cost) is not None
                if ready and name in RESPONSES:
                    horizon = 'reserve'
                elif ready and self.preserves_response(mana_cost):
                    horizon = 'now'
                else:
                    with self.projected_mana(next_turn=True):
                        feasible = land or self.mana_plan(mana_cost) is not None
                    horizon = 'next_turn' if feasible else 'unavailable'
                # Gamble can discard the fetched card with no other card in hand.
                risk = -12 if tutor == 'Gamble' and not paid and len(self.hand) <= 1 else 0
                value = base_scores[key]
                value += {'now': 4, 'reserve': 2, 'next_turn': -2, 'unavailable': -20}[horizon]
                scored.append(dict(target=key, horizon=horizon, value=value + risk))
        return max(scored, key=lambda p: p['value'], default=None)

    def should_tutor(self, tutor):
        plan = self.planned_tutor(tutor)
        if not plan or plan['horizon'] == 'unavailable':
            return False
        if tutor == 'Gamble' and len(self.hand) <= 1:
            return False
        if tutor == 'Diabolic Intent':
            victim = min(self.units(0), key=self.sacrifice_cost_score, default=None)
            if victim is None or (self.sacrifice_cost_score(victim) > 6 and plan['value'] < 10):
                return False
        # Prefer an already-held, castable play when it serves the same goal.
        from .integration_spells import RESPONSES
        target = self.cards[plan['target']]['name']
        roles = (
            {'Adeline, Resplendent Cathar', "Caesar, Legion's Emperor",
             'Anim Pakal, Thousandth Moon', 'Ainok Strike Leader', 'Hero of Bladehold',
             'Battle Angels of Tyr', 'Voice of Victory'},
            {'Aurelia, the Warleader', 'Blade Historian', 'Karlach, Fury of Avernus'},
            {'Sol Ring', 'Arcane Signet', 'Talisman of Conviction', 'Talisman of Hierarchy', "Jeska's Will"},
            {'Viscera Seer', 'Phyrexian Altar', "Ashnod's Altar", 'Warren Soultrader',
             'Goblin Bombardment', 'Phyrexian Tower'},
        )
        with self.projected_mana() as _:
            for key in self.hand:
                name = self.cards[key]['name']
                if name == tutor or name in PLANNED_TUTORS or name in RESPONSES:
                    continue
                if self.cards[key]['kind'] == 'land' or self.mana_plan(self.card_cost(name)) is None:
                    continue
                if any(target in group and name in group for group in roles):
                    return False
                if plan['horizon'] == 'next_turn' and any(name in group for group in roles):
                    return False
        return True

    def main_action_score(self, key, default):
        if key == getattr(self, 'planned_tutor_target', None):
            # Once the target is available, spend its reserved mana before
            # unrelated development. Normal legality/response checks still apply.
            return default + 15
        name = self.cards[key]['name']
        if name not in PLANNED_TUTORS:
            return default
        plan = self.planned_tutor(name)
        if not plan:
            return default - 10
        # A tutor that immediately unlocks a useful play can compete with
        # development; a delayed target should usually wait behind it.
        return default + max(-2, min(4, (plan['value'] - 3) / 3))
